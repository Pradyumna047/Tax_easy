# SteuerAssistent - German Tax Advisor RAG Chatbot

**Live app: https://tax-easy.onrender.com** : hosted on a free tier, so the first request
after a period of inactivity takes about a minute while the service wakes up.

**Live demo:  https://www.loom.com/share/419d3cb407c84a9385a94282d6079ada**

A hallucination-resistant chatbot for German tax law, grounded via retrieval-augmented generation (RAG) over:

- **EStG** (Einkommensteuergesetz / income tax), **UStG** (Umsatzsteuergesetz / VAT), **AO** (Abgabenordnung / general tax code): downloaded directly from [gesetze-im-internet.de](https://www.gesetze-im-internet.de) (Bundesministerium der Justiz).
- **BFH** (Bundesfinanzhof) court rulings: pulled from the official [rechtsprechung-im-internet.de](https://www.rechtsprechung-im-internet.de) RSS feed.

The backend embeds this text with Google's `gemini-embedding-001` and stores it in a local persistent Chroma vector database. Answers are generated with Gemini `gemini-3.6-flash` (temperature `0.1`), strictly grounded in retrieved context, with every answer citing its exact source (§ or ruling) and linking back to the official document.

Both model ids are configurable in `backend/.env`. Note that Google retires older models for
new API keys, `gemini-2.5-flash` and `text-embedding-004` both return `404 "no longer
available"` on keys created after their retirement, so if generation or embedding suddenly
fails with a 404, check the model id first.

## Prerequisites

- **Python 3.11+** (this repo was scaffolded in an environment without a working Python install, install one from [python.org](https://www.python.org/downloads/) before continuing)
- **Node.js 18+** (already available)
- A Google AI Studio API key with access to Gemini and the embeddings API: https://aistudio.google.com/apikey

## 1. Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` and set `GOOGLE_API_KEY=<your key>`.

### Run ingestion once (before starting the server)

This downloads EStG/UStG/AO, parses and chunks them, embeds them, and stores them in Chroma. It also does a first-run "baseline" sync of the BFH ruling feed (no historical backfill. Only rulings published *after* the baseline run will be ingested on subsequent runs).

```bash
python -m app.ingestion.cli all
```

Re-running this command later (e.g. weekly) is safe and idempotent: laws are re-parsed and upserted (no duplicates), and only *new* BFH rulings since the last run are downloaded and added. This is the script to hook into a scheduler (cron / Windows Task Scheduler) for weekly updates, that wiring isn't set up yet, so run it manually for now:

```bash
python -m app.ingestion.cli rulings   # weekly update only
```

### Start the API server

```bash
uvicorn app.main:app --reload --port 8000
```

Check it's healthy and the knowledge base is populated:

```bash
curl http://localhost:8000/api/health
```

## 2. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 : the Vite dev server proxies `/api` requests to the backend on port 8000.

## Project structure

```
backend/app/
  core/config.py     Settings loaded from backend/.env
  ingestion/          Download, parse, chunk, embed & store pipeline (CLI: app.ingestion.cli)
  rag/                 Embeddings, LLM, vector store, retriever, prompt, chain
  analytics/           Collection store for submitted input + inspection CLI
  api/                  FastAPI routes (/api/chat, /api/health, /api/analytics/*)
frontend/src/
  components/          Chat UI (ChatWindow, MessageBubble, CitationPill, LanguageToggle, DisclaimerBanner)
  i18n/                 DE/EN translations + language context
  api/client.ts         Calls the backend chat endpoint
```

## Analytics: collected user input

Submitted tax-profile details and chat questions are recorded for later analysis in
`backend/data/analytics.sqlite3` (created automatically on first write).

Two event types land in the single `events` table:

- `profile_submit` : written when the user clicks **Apply details** in the tax-profile panel.
- `chat_message` : written for every question, including the profile attached at the time and
  an `outcome` of `answered`, `quota_exhausted`, or `error`, so failed answers stay visible.

Profile fields are stored both as flattened columns (so analysis is plain SQL) and as a
`profile_json` snapshot, which keeps older rows readable if the profile schema gains fields.

Inspect or export it locally:

```bash
python -m app.analytics.cli summary
```

```bash
python -m app.analytics.cli export -o events.csv
```

Design decisions worth knowing:

- **Write-only over HTTP.** There is deliberately no endpoint that reads the data back out, so
  it cannot be pulled from the server by an unauthenticated caller. Reading is local-only, via
  the CLI above.
- **No IP address, user agent, or account id is stored.** Events are grouped only by a
  pseudonymous, client-generated session id held in the visitor's `localStorage`.
- **Collection never breaks a request.** Analytics write failures are logged and swallowed.
- **Kill switch**: set `ANALYTICS_ENABLED=false` in `backend/.env` to stop collecting entirely.
- The database is gitignored because it holds self-reported personal data (income, family
  situation, medical costs). If you deploy this, that data brings **GDPR obligations**, a
  lawful basis for processing, a privacy policy, a retention limit, and a way to honour
  deletion requests. The in-app note tells users their submissions are stored for analysis,
  but that note is not by itself a privacy policy.

## Notes on scope

- Court ruling ingestion only covers the **Bundesfinanzhof (BFH)**, Germany's federal fiscal/tax court which is the most directly tax-relevant of the courts published on rechtsprechung-im-internet.de.
- No historical ruling backfill was performed by design; only EStG/UStG/AO (always ingested in full current-consolidated form) plus BFH rulings published from the first ingestion run onward are in the knowledge base.
- The chatbot provides general information, as well as custom response. These are not official binding tax advice, this is stated in the UI disclaimer and enforced in the system prompt.
- System is flexible enough to be integrated with open model LLMs instead of close model LLMs for NLP. It'll give the host absolute control over system parameters and can be tuned at will as per needs.
