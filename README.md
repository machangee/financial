# FinSignal — Financial News Search & Insight Engine

A full-stack hybrid search engine for financial news:

- **Frontend** — React + TypeScript + Vite + Tailwind CSS + lucide-react, styled as a
  premium fintech landing page (`frontend/`)
- **Backend** — FastAPI serving a hybrid BM25 + semantic retrieval engine (`backend/`)
- **Database** — SQLite (`backend/data/news.db`), auto-seeded from a bundled corpus
  of 135 articles on first start
- **Docs** — system explanation in `docs/Financial_News_Search_Engine.docx`
  (regenerate with `py docs/generate_docx.py`)

## How it works

Every query is scored twice — once with BM25 keyword matching (with finance-aware
synonym expansion, phrase normalization, stopword removal, stemming and title
boosting) and once with semantic vector similarity — then fused with Reciprocal
Rank Fusion, blended with query-type-adaptive weights, and boosted by recency.
Queries with no relevant coverage return zero results instead of noise.

The semantic side prefers sentence-transformers + FAISS when installed, and
automatically falls back to a built-in TF-IDF embedder + numpy index so the
system runs on a fresh machine with no large downloads.

## Run the backend (port 8000)

```powershell
cd backend
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload --port 8000
```

First start creates and seeds the SQLite database automatically.
API docs: http://127.0.0.1:8000/docs

Optional:
- Set `NEWSAPI_KEY` and call `POST /api/refresh` (or click **Refresh Feed** in
  the UI) to ingest fresh headlines.
- `py -m pip install sentence-transformers faiss-cpu` for the strongest
  semantic quality (multi-GB torch download).

## Run the frontend (port 5173)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — Vite proxies `/api/*` to the backend on port 8000.

## Fonts

The design specifies TT Norms Pro (a commercial typeface). Drop the licensed
`tt-norms-pro-regular.woff2` / `tt-norms-pro-semibold.woff2` files into
`frontend/public/fonts/`; until then the UI falls back to Inter / system fonts.

## Try these queries

- `Fed rate decision impact` — abstract query, semantic weighting dominates
- `tech earnings this week` — synonym expansion matches profit / results / EPS
- `oil price outlook` — oil expands to crude, Brent, WTI
- `purple elephant ballet` — demonstrates the no-information gate (0 results)
