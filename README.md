<div align="center">

# SteuerAssistent

### German tax law chatbot that cites the paragraph behind every answer

[![Live app](https://img.shields.io/badge/Live_app-tax--easy.onrender.com-2ea44f?style=for-the-badge&logo=render&logoColor=white)](https://tax-easy.onrender.com)
[![Demo video](https://img.shields.io/badge/Demo-Loom-625DF5?style=for-the-badge&logo=loom&logoColor=white)](https://www.loom.com/share/419d3cb407c84a9385a94282d6079ada)

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-3.6_Flash-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)
![Chroma](https://img.shields.io/badge/Chroma-vector_DB-FF6446?style=flat-square)
![React](https://img.shields.io/badge/React-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![DE/EN](https://img.shields.io/badge/UI-Deutsch_%7C_English-black?style=flat-square)

</div>

> [!NOTE]
> The live app runs on a free tier. The first request after a quiet period takes about a minute while the service wakes up.

---

## What it is

A hallucination-resistant chatbot for German tax law, grounded through retrieval-augmented generation over official sources. Answers are generated at temperature `0.1`, strictly from retrieved context, and every answer cites its exact source (§ or ruling) with a link back to the official document.

### Knowledge base

| Source | What | Origin |
|---|---|---|
| **EStG** | Einkommensteuergesetz (income tax) | [gesetze-im-internet.de](https://www.gesetze-im-internet.de) (Bundesministerium der Justiz) |
| **UStG** | Umsatzsteuergesetz (VAT) | gesetze-im-internet.de |
| **AO** | Abgabenordnung (general tax code) | gesetze-im-internet.de |
| **BFH rulings** | Bundesfinanzhof decisions | [rechtsprechung-im-internet.de](https://www.rechtsprechung-im-internet.de) RSS feed |

## How it works

```mermaid
flowchart LR
  subgraph Ingest["Ingestion · python -m app.ingestion.cli"]
    L["EStG · UStG · AO<br/>(full, consolidated)"] --> P["parse + chunk"]
    R["BFH RSS feed<br/>(new rulings only)"] --> P
    P --> E["gemini-embedding-001"] --> C[("Chroma<br/>persistent store")]
  end

  subgraph Serve["Query · FastAPI /api/chat"]
    Q["Question + tax profile"] --> RT["retriever"]
    C --> RT
    RT --> G["Gemini 3.6 Flash<br/>temp 0.1, context-only prompt"]
    G --> A["Answer + § / ruling citations"]
  end

  UI["React UI<br/>DE / EN"] --> Q
  A --> UI
```

Both model ids are configurable in `backend/.env`.

> [!WARNING]
> Google retires older models for new API keys. `gemini-2.5-flash` and `text-embedding-004` both return `404 "no longer available"` on keys created after their retirement. If generation or embedding suddenly fails with a 404, check the model id first.

## Project structure

```
backend/app/
  core/config.py     Settings loaded from backend/.env
  ingestion/         Download, parse, chunk, embed & store pipeline (CLI: app.ingestion.cli)
  rag/               Embeddings, LLM, vector store, retriever, prompt, chain
  analytics/         Collection store for submitted input + inspection CLI
  api/               FastAPI routes (/api/chat, /api/health, /api/analytics/*)
frontend/src/
  components/        Chat UI (ChatWindow, MessageBubble, CitationPill, LanguageToggle, DisclaimerBanner)
  i18n/              DE/EN translations + language context
  api/client.ts      Calls the backend chat endpoint
```

## Run it locally

<details>
<summary><b>Prerequisites</b></summary>

<br>

- **Python 3.11+** from [python.org](https://www.python.org/downloads/)
- **Node.js 18+**
- A Google AI Studio API key with access to Gemini and the embeddings API: https://aistudio.google.com/apikey

</details>

<details>
<summary><b>1 · Backend setup</b></summary>

<br>

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` and set `GOOGLE_API_KEY=<your key>`.

**Run ingestion once, before starting the server.** This downloads EStG/UStG/AO, parses and chunks them, embeds them, and stores them in Chroma. It also does a first-run "baseline" sync of the BFH ruling feed (no historical backfill; only rulings published *after* the baseline run are ingested on later runs).

```bash
python -m app.ingestion.cli all
```

Re-running later (e.g. weekly) is safe and idempotent: laws are re-parsed and upserted with no duplicates, and only *new* BFH rulings since the last run are added. This is the script to hook into a scheduler (cron / Windows Task Scheduler). That wiring isn't set up yet, so run it manually for now:

```bash
python -m app.ingestion.cli rulings   # weekly update only
```

**Start the API server:**

```bash
uvicorn app.main:app --reload --port 8000
```

Check it's healthy and the knowledge base is populated:

```bash
curl http://localhost:8000/api/health
```

</details>

<details>
<summary><b>2 · Frontend setup</b></summary>

<br>

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Vite dev server proxies `/api` requests to the backend on port 8000.

</details>

<details>
<summary><b>Deploying</b></summary>

<br>

See [DEPLOY.md](DEPLOY.md). The `Dockerfile` builds the React app and serves it from FastAPI, so one Render service covers both UI and API.

</details>

## Analytics: collected user input

Submitted tax-profile details and chat questions are recorded for later analysis in `backend/data/analytics.sqlite3` (created on first write). Two event types land in a single `events` table:

| Event | Written when |
|---|---|
| `profile_submit` | The user clicks **Apply details** in the tax-profile panel |
| `chat_message` | Every question, with the profile attached at the time and an `outcome` of `answered`, `quota_exhausted` or `error`, so failed answers stay visible |

Profile fields are stored both as flattened columns (so analysis is plain SQL) and as a `profile_json` snapshot, which keeps older rows readable if the profile schema gains fields.

```bash
python -m app.analytics.cli summary
python -m app.analytics.cli export -o events.csv
```

### Privacy decisions

- **Write-only over HTTP.** No endpoint reads the data back out, so it cannot be pulled from the server by an unauthenticated caller. Reading is local-only, via the CLI.
- **No IP address, user agent or account id is stored.** Events are grouped only by a pseudonymous, client-generated session id held in the visitor's `localStorage`.
- **Collection never breaks a request.** Analytics write failures are logged and swallowed.
- **Kill switch:** set `ANALYTICS_ENABLED=false` in `backend/.env` to stop collecting entirely.

> [!CAUTION]
> The database is gitignored because it holds self-reported personal data (income, family situation, medical costs). If you deploy this, that data brings **GDPR obligations**: a lawful basis for processing, a privacy policy, a retention limit, and a way to honour deletion requests. The in-app note tells users their submissions are stored for analysis, but that note is not by itself a privacy policy.

## Scope notes

- Ruling ingestion covers only the **Bundesfinanzhof (BFH)**, Germany's federal fiscal court and the most directly tax-relevant of the courts published on rechtsprechung-im-internet.de.
- No historical ruling backfill was done, by design. The knowledge base holds EStG/UStG/AO in full current-consolidated form, plus BFH rulings published from the first ingestion run onward.
- Answers are general information and profile-specific responses, **not binding tax advice**. This is stated in the UI disclaimer and enforced in the system prompt.
- The LLM layer can be swapped for an open-weight model, which would give the host full control over system parameters and tuning.

---

<div align="center">

**Pradyumna Shetty** · [LinkedIn](https://www.linkedin.com/in/pradyumna-shetty-534a14132/) · [Portfolio](https://portfolio-gamma-teal-22.vercel.app)

</div>
