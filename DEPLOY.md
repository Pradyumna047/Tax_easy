# Deploying for free

The backend is a Python process (FastAPI + Chroma + Gemini calls), so it needs a host that
runs containers. A Hugging Face **Static** Space cannot run it — static Spaces serve only
HTML/CSS/JS from a CDN.

> **Never call Gemini directly from the browser** to work around that. It would put your API
> key in public JavaScript where anyone can read and drain it. The key must stay server-side.

Two routes below. **Route A is simpler** — one service, one URL, no CORS.

---

## Route A (recommended): everything on Render's free tier

The [`Dockerfile`](Dockerfile) builds the React app and serves it from FastAPI, so a single
service covers UI + API. Render injects `$PORT`, which the container already honours.

Free tier: 512 MB RAM, no credit card. It **spins down after ~15 minutes idle**, so the
first visit after a quiet period takes ~1 minute to wake.

### 1. Commit the vector store

The container needs the Chroma store, or it starts with an empty knowledge base and answers
"not in the available sources" to everything. `.gitignore` already includes
`backend/data/chroma/` (~39 MB) while keeping `analytics.sqlite3`, `raw/` and `processed/`
local.

```bash
git add -A && git commit -m "Add deployment config and vector store" && git push
```

### 2. Create the service

1. Sign up at https://render.com (free, no card for free web services).
2. **New → Web Service** → **Build and deploy from a Git repository** → connect
   `Pradyumna047/Tax_easy`.
3. Render detects the `Dockerfile`. Confirm:
   - **Language / Runtime**: Docker
   - **Instance Type**: **Free**
4. Under **Environment Variables**, add your key — never commit it:

   | Key | Value |
   | --- | --- |
   | `GOOGLE_API_KEY` | your Google AI Studio key |

   Optional: `GEMINI_MODEL` (default `gemini-3.6-flash`), `EMBEDDING_MODEL`
   (default `gemini-embedding-001`), `ANALYTICS_ENABLED` (`false` to stop collecting input).
5. **Create Web Service**. The first build takes several minutes (installing `chromadb`).

Alternatively, since [`render.yaml`](render.yaml) is in the repo, use **New → Blueprint** and
Render reads the configuration from it, prompting only for `GOOGLE_API_KEY`.

### 3. Verify

Your URL will be `https://tax-easy.onrender.com` (or similar — Render shows it):

- `/` — the chat UI loads
- `/api/health` — should report `{"status":"ok","chroma_ok":true,"indexed_chunks":900}`

If `indexed_chunks` is `0`, the vector store didn't reach the image — check
`git ls-files backend/data/chroma` lists 6 files.

That URL is the link you share. Done.

---

## Route B: UI on your Hugging Face Static Space + backend on Render

Use this if you want to keep the static Space you already created. The UI loads instantly
from HF's CDN; the backend still lives on Render. Cost: two deployments and CORS setup.

### 1. Deploy the backend on Render

Follow Route A steps 1–2. Add one more environment variable so the browser is allowed to
call it from the Space's origin:

| Key | Value |
| --- | --- |
| `CORS_ORIGINS` | `https://pradyumna047-tax-easy.static.hf.space` |

Use your Space's actual URL. Multiple origins can be comma-separated. Note the backend will
still serve its own copy of the UI at the Render URL; that's harmless.

### 2. Build the UI pointing at that backend

`VITE_API_BASE_URL` is baked in at build time:

```bash
cd frontend && VITE_API_BASE_URL=https://tax-easy.onrender.com npm run build
```

On Windows PowerShell:

```powershell
cd frontend; $env:VITE_API_BASE_URL="https://tax-easy.onrender.com"; npm run build
```

Confirm the URL made it into the bundle:

```bash
grep -o "https://tax-easy.onrender.com" frontend/dist/assets/*.js | head -1
```

### 3. Push the built UI to the Space

A static Space serves `index.html` from its **repo root**, so the *contents* of `dist/` go at
the top level — not the whole project.

```bash
git clone https://huggingface.co/spaces/Pradyumna047/Tax_easy hf-space
```

```bash
cp -r frontend/dist/* hf-space/
```

The Space also needs static-Space frontmatter in its own `README.md`:

```
---
title: Tax Easy
emoji: 🧾
colorFrom: blue
colorTo: purple
sdk: static
pinned: false
---
```

Then commit and push (password = an access token with **write** scope from
https://huggingface.co/settings/tokens):

```bash
cd hf-space && git add -A && git commit -m "Deploy UI" && git push
```

Repeat steps 2–3 whenever the UI changes.

> The project `README.md` already carries `sdk: static` frontmatter. That only takes effect
> in a repo Hugging Face actually serves as a Space, so it does nothing on GitHub and nothing
> for Route A — what matters is the frontmatter in the **Space repo's own** README, alongside
> the `index.html` at its root.

---

## Things to know before sharing the link publicly

- **Anyone with the link spends your API quota.** The free Google tier allows 1000 embedding
  calls/day and every question costs one. `/api/chat` has no authentication or rate limiting,
  so a handful of curious visitors can exhaust it.
- **The knowledge base holds AO + EStG only** (900 chunks). Ingestion stopped before UStG, so
  VAT questions correctly answer "not in the available sources". To fix: run
  `python -m app.ingestion.cli all` locally, commit `backend/data/chroma/` again, and push —
  Render redeploys automatically.
- **Collected analytics data is ephemeral.** Free hosts reset the disk on every deploy or
  restart, so `analytics.sqlite3` is lost. Durable collection needs an external database.
- **Publicly collecting personal data has legal weight.** The profile form gathers income,
  family situation and medical costs. Once real people use it, GDPR applies: lawful basis,
  privacy policy, retention limit, and a way to honour deletion requests. The in-app note
  tells users their submissions are stored, but it is not a privacy policy. Set
  `ANALYTICS_ENABLED=false` if you'd rather not collect from public visitors.
- **512 MB is tight.** `chromadb` pulls in `onnxruntime`, and the HNSW index loads into
  memory. It should fit, but if Render reports out-of-memory, that's the cause — the fix is a
  paid instance or a lighter vector store.

## Local production check

```bash
cd frontend && npm run build && cp -r dist ../backend/static
```

```bash
cd backend && uvicorn app.main:app --port 8000
```

http://localhost:8000 then serves the built app with `/api/*` working, exactly as the
container does. Delete `backend/static/` afterwards to return to the Vite dev workflow.
