"""Generate the system documentation as a Word (.docx) file.

Run:  py generate_docx.py
Output: Financial_News_Search_Engine.docx (same folder)
"""

import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

OUT = os.path.join(os.path.dirname(__file__), "Financial_News_Search_Engine.docx")

ACCENT = RGBColor(0x2B, 0x26, 0x44)


def style_document(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    for level, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        st = doc.styles[level]
        st.font.color.rgb = ACCENT
        st.font.size = Pt(size)


def bullets(doc: Document, items: list[str], style: str = "List Bullet") -> None:
    for item in items:
        doc.add_paragraph(item, style=style)


def table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            t.rows[r].cells[c].text = val
    doc.add_paragraph()


doc = Document()
style_document(doc)

# ── Cover ─────────────────────────────────────────────────────────────────────
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run("\n\n\nFinSignal — Financial News Search & Insight Engine")
run.font.size = Pt(28)
run.bold = True
run.font.color.rgb = ACCENT

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("A Hybrid BM25 + Semantic Retrieval System for Financial News\n"
                "React · TypeScript · Vite · Tailwind CSS · FastAPI · SQLite")
r.font.size = Pt(13)

meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
meta.add_run("\nSystem Documentation — July 2026").font.size = Pt(11)

doc.add_page_break()

# ── 1. Introduction ───────────────────────────────────────────────────────────
doc.add_heading("1. Introduction", level=1)
doc.add_paragraph(
    "FinSignal, the Financial News Search & Insight Engine, is a full-stack web application "
    "that retrieves the most relevant financial news for a user's query. It "
    "combines two complementary retrieval methods — BM25 keyword matching and "
    "semantic vector search — into a single hybrid ranking, enriched with "
    "finance-specific query expansion and a recency boost that favours fresh "
    "market coverage."
)
doc.add_paragraph(
    "The system is delivered as a premium, fintech-style single-page web "
    "application (React + TypeScript + Vite + Tailwind CSS) backed by a FastAPI "
    "service and a SQLite database. A user types a question in natural "
    "language — for example “Fed rate decision impact” — and receives a ranked "
    "list of articles, each annotated with its source, category, publication "
    "recency and a transparent confidence score."
)

doc.add_heading("2. Problem and Motivation", level=1)
bullets(doc, [
    "Financial professionals need fast access to relevant news across multiple domains (macro, equities, energy, technology, crypto).",
    "Traditional keyword search fails when the query uses different words from the article — “earnings” vs. “net income”, “rate hike” vs. “monetary tightening”.",
    "Finance is unusually rich in technical synonyms and multi-word phrases, so matching meaning matters as much as matching words.",
    "Purely semantic search, on the other hand, can drift off-topic and miss exact fact-level matches (tickers, figures, names).",
    "The project solves this by combining keyword precision, semantic relevance, domain-aware query expansion and recency into one explainable ranking.",
])

# ── 3. Architecture ───────────────────────────────────────────────────────────
doc.add_heading("3. System Architecture", level=1)
doc.add_paragraph(
    "The application follows a clean three-tier architecture. The React "
    "frontend communicates with the FastAPI backend over a JSON REST API "
    "(proxied through Vite in development); the backend persists the news "
    "corpus in SQLite and holds the in-memory search indexes."
)
doc.add_paragraph(
    "Browser (React SPA)  →  REST /api/*  →  FastAPI  →  Hybrid Search Engine  "
    "→  SQLite (articles) + in-memory BM25 & vector indexes",
    style="Intense Quote",
)

doc.add_heading("3.1 Technology Stack", level=2)
table(doc,
      ["Layer", "Technology", "Role"],
      [
          ["Frontend", "React 19, TypeScript, Vite, Tailwind CSS, lucide-react",
           "Fintech-style landing page with integrated search UI"],
          ["Backend", "FastAPI + Uvicorn (Python 3.13)",
           "REST API, search orchestration, news ingestion"],
          ["Database", "SQLite",
           "Persistent article store with URL-level deduplication"],
          ["Lexical search", "BM25 (rank-bm25) with NLP preprocessing",
           "Exact and phrase-level keyword relevance"],
          ["Semantic search", "Sentence-transformer embeddings + FAISS (with a "
           "built-in TF-IDF/numpy fallback)", "Meaning-level similarity"],
          ["Data source", "NewsAPI (business, technology, science headlines)",
           "Fresh news ingestion on demand"],
      ])

doc.add_heading("3.2 Backend Components", level=2)
table(doc,
      ["Module", "Responsibility"],
      [
          ["main.py", "FastAPI application: /api/search, /api/stats, /api/refresh, /api/health; CORS for the Vite dev server; builds the engine at startup."],
          ["database.py", "SQLite schema and persistence: articles table with UNIQUE(url) deduplication; seeds itself from the bundled news.csv corpus; computes hours_ago from the published timestamp at read time."],
          ["news.py", "NewsAPI fetcher: business + technology + science, retry with backoff, rich text field (title + description + content snippet), inserts into SQLite."],
          ["bm25_engine.py", "BM25Okapi wrapper with lower-casing, punctuation stripping, finance-aware stopword removal, lightweight stemming and 3× title boosting."],
          ["embeddings.py", "Sentence-embedding module: finance-tuned transformer preferred, cached to disk by corpus hash; falls back to an internal TF-IDF vectorizer when the transformer stack is not installed."],
          ["faiss_index.py", "Cosine-similarity vector index (FAISS IndexFlatIP on L2-normalised vectors), with an exact numpy fallback exposing the identical API."],
          ["finance_terms.py", "60+ financial synonym mappings and phrase normalization (“interest rate”, “rate hike”, “quantitative easing” …) used to expand queries."],
          ["hybrid_search.py", "The ranking core: query classification, BM25 + semantic scoring, Reciprocal Rank Fusion, weighted blending, recency boost, filters and no-information detection."],
      ])

doc.add_heading("3.3 Frontend Components", level=2)
table(doc,
      ["Component", "Responsibility"],
      [
          ["App.tsx", "Composition and state: runs searches, holds results, category filter and corpus statistics."],
          ["Navbar.tsx", "Transparent navigation bar over the hero with the FinSignal logo and a “Refresh Feed” action that triggers /api/refresh."],
          ["HeroSection.tsx", "Full-screen hero with background video, headline, the main search bar and quick-query chips, plus a marquee of publications present in the indexed corpus."],
          ["ResultsSection.tsx", "Ranked result cards showing source, category, recency, confidence bar and the semantic/BM25 score breakdown; category filter chips; loading, error and “no information” states."],
          ["InfoSection.tsx", "“Meet FinSignal.” explainer cards describing hybrid fusion, financial synonym expansion and automated ingestion."],
          ["BackedBySection.tsx / BrandMarquee.tsx", "Infinite CSS-keyframe marquees (22s and 30s, translating 0 → −50% over a duplicated track) showing corpus publications and the real technology stack."],
          ["UseCasesSection.tsx", "Large video card presenting the analyst use case."],
      ])

# ── 4. Search methodology ─────────────────────────────────────────────────────
doc.add_heading("4. Search Methodology", level=1)

doc.add_heading("4.1 Query Understanding", level=2)
bullets(doc, [
    "Phrase normalization: multi-word financial concepts (“interest rate”, “rate hike”, “quantitative easing”, “balance sheet”…) are collapsed into single tokens before expansion so they are treated as one unit.",
    "Financial query expansion: each recognised term contributes up to four domain synonyms — e.g. earnings → eps, profit, net income, ebitda — feeding the lexical (BM25) side of the search.",
    "Query classification: regular-expression heuristics label each query abstract (impact, outlook, trend…), concrete (price, when, how much…) or mixed, which controls the lexical-vs-semantic weighting.",
])

doc.add_heading("4.2 Dual Scoring", level=2)
bullets(doc, [
    "BM25 lexical scoring over preprocessed tokens (stopword removal, light stemming) with the article title repeated three times to reflect its higher signal density.",
    "Semantic scoring: documents and the query are embedded as L2-normalised vectors and compared by inner product (exact cosine similarity) in a FAISS IndexFlatIP index (or the numpy fallback).",
])

doc.add_heading("4.3 Fusion and Ranking", level=2)
doc.add_paragraph(
    "The two ranked lists are merged with Reciprocal Rank Fusion "
    "(score = Σ 1/(60 + rank)), which rewards documents that both methods "
    "rank highly without requiring the raw scores to be comparable. The RRF "
    "score (70%) is blended with a normalised weighted score combination "
    "(30%), where the weights adapt to the query type:"
)
table(doc,
      ["Query type", "Semantic weight", "BM25 weight", "Rationale"],
      [
          ["Abstract", "0.75", "0.25", "“Impact/outlook” questions need meaning-level matching"],
          ["Concrete", "0.40", "0.60", "Fact questions need exact term precision"],
          ["Mixed", "0.60", "0.40", "Balanced default"],
      ])
bullets(doc, [
    "Recency boost: an exponential decay term (half-life 48 hours) is added so fresh coverage of equally relevant stories ranks first.",
    "No-information detection: if neither the best semantic similarity nor the best BM25 score clears its confidence floor, the engine returns an empty result set instead of noise — the UI explains this to the user.",
    "Metadata filters: results can be restricted by source, category and maximum age before the final cut-off.",
])

# ── 5. Comparison ─────────────────────────────────────────────────────────────
doc.add_heading("5. Comparison with Other Search Approaches", level=1)
table(doc,
      ["Approach", "Strengths", "Weaknesses"],
      [
          ["Keyword-only (BM25 / Elasticsearch / Solr)",
           "Precise when wording matches; fast and mature; easy metadata filtering",
           "Blind to synonyms and paraphrases; misses relevant content when wording differs; sensitive to tokenization"],
          ["Semantic-only (embeddings + vector search)",
           "Finds meaningfully related documents; robust to paraphrasing; good for abstract questions",
           "Can drift off-target; may ignore exact fact-level matches; heavier computationally"],
          ["Hybrid (this project)",
           "Combines keyword precision with semantic understanding; domain-aware expansion improves coverage; recency keeps answers timely; explainable per-result scores",
           "Requires tuning of blending weights and thresholds; more moving parts than a single method"],
      ])
doc.add_paragraph(
    "Compared with a general-purpose engine such as Google, this system is "
    "deliberately narrow: it searches a curated financial news corpus rather "
    "than the open web, uses no link authority or personalisation, and every "
    "ranking factor (lexical score, semantic score, recency) is visible in the "
    "result payload. For finance-specific questions this makes it more "
    "tailored and more explainable, while Google offers broader coverage with "
    "less predictable relevance for a focused finance task."
)

# ── 6. API ────────────────────────────────────────────────────────────────────
doc.add_heading("6. REST API Reference", level=1)
table(doc,
      ["Endpoint", "Method", "Description"],
      [
          ["/api/health", "GET", "Liveness probe; reports document count and active semantic backend."],
          ["/api/stats", "GET", "Corpus size, available sources and categories, last fetch time."],
          ["/api/search", "GET", "Hybrid search. Parameters: q (query), k (max results), sources, categories (comma-separated filters), max_hours (recency filter), recency_boost (bool). Returns query type, expanded query, related terms and ranked results with per-result scores."],
          ["/api/refresh", "POST", "Fetches fresh headlines from NewsAPI, deduplicates into SQLite and rebuilds the indexes."],
      ])

# ── 7. UI ─────────────────────────────────────────────────────────────────────
doc.add_heading("7. User Interface", level=1)
doc.add_paragraph(
    "The frontend is a premium fintech-style landing page on a #F5F5F5 "
    "background, using the TT Norms Pro typeface with tight negative "
    "letter-spacing and a maximum content width of 88rem. All copy on the "
    "page describes what the system actually does. The page renders, in order:"
)
bullets(doc, [
    "A full-screen hero with a background video, a transparent navigation bar (FinSignal wordmark + Refresh Feed action), the headline “Your Markets, Decoded”, the primary search bar, quick-query chips (e.g. “Fed rate decision impact”) and a marquee of publications actually present in the corpus (The Wall Street Journal, CNBC, Barron's, Forbes, Fox Business, TechCrunch, The Verge).",
    "A results section that scrolls into view on search: category filter chips, an explanation of how the query was classified, related financial terms, and ranked cards showing source, category, recency, a confidence bar and the semantic/BM25 breakdown. The top result is highlighted on a deep-violet (#2B2644) card.",
    "An information section (“Meet FinSignal.”) with three feature cards explaining fusion ranking, synonym expansion and automated ingestion.",
    "A technology marquee (FastAPI, React, BM25, FAISS, Sentence Transformers, SQLite, NewsAPI, Tailwind CSS) and a large video use-case card for analysts.",
])
doc.add_paragraph(
    "All videos autoplay muted with playsInline for mobile compatibility; "
    "buttons use 200 ms colour transitions; the two marquees run as pure CSS "
    "keyframe animations (22 s and 30 s) translating a duplicated track from "
    "0 to −50% for a seamless loop."
)

# ── 8. Demonstration ──────────────────────────────────────────────────────────
doc.add_heading("8. Demonstration Narrative", level=1)
bullets(doc, [
    "“Fed rate decision impact” — an abstract query: semantic weighting dominates and surfaces Federal Reserve, inflation and market-reaction coverage.",
    "“tech earnings this week” — a mixed query: earnings headlines, guidance and analyst commentary, with the synonym expansion also matching “profit” and “results”.",
    "“oil price outlook” — energy-sector news and macro drivers, with “oil” expanded to crude, Brent, WTI and petroleum.",
    "An off-domain query (e.g. “purple elephant ballet”) — demonstrates the no-information gate: the engine returns zero results rather than irrelevant noise.",
])
doc.add_paragraph(
    "During a defense demo, point out the confidence bar and the separate "
    "semantic and BM25 scores on each card: they show exactly why a result "
    "ranked where it did, which is the system's key advantage over an opaque "
    "black-box ranking."
)

# ── 9. Strengths / limitations ────────────────────────────────────────────────
doc.add_heading("9. Strengths and Limitations", level=1)
doc.add_heading("Strengths", level=2)
bullets(doc, [
    "Strong hybrid retrieval model with explainable, per-result scoring.",
    "Finance-aware query expansion (60+ synonym maps, phrase normalization).",
    "Fresh news ranking through an exponential recency boost.",
    "Modular design: ingestion, lexical search, semantic search, fusion and the API are independent modules.",
    "Graceful degradation: without the transformer/FAISS stack installed, the system automatically switches to a TF-IDF + numpy backend and stays fully functional.",
    "Clean, modern single-page interface with loading, error and empty states.",
])
doc.add_heading("Limitations", level=2)
bullets(doc, [
    "Relies on the quality and freshness of NewsAPI data (and its API key/quota).",
    "Semantic quality depends on which embedding backend is available; the TF-IDF fallback is lexical in nature.",
    "No user personalisation or long-term learning yet.",
    "No offline evaluation metrics (precision/recall) implemented in this version.",
])

doc.add_heading("10. Future Work", level=1)
bullets(doc, [
    "Offline evaluation with labelled relevance judgements (precision/recall, nDCG).",
    "Financial entity recognition and knowledge-graph enrichment.",
    "Broader data sources beyond news headlines (filings, transcripts).",
    "Per-result explanations rendered in the UI (“why this ranked here”).",
    "A user feedback loop to tune fusion weights continuously.",
])

# ── 11. Running ───────────────────────────────────────────────────────────────
doc.add_heading("11. How to Run the System", level=1)
doc.add_heading("Backend (FastAPI, port 8000)", level=2)
doc.add_paragraph("cd backend", style="Intense Quote")
doc.add_paragraph("py -m pip install -r requirements.txt", style="Intense Quote")
doc.add_paragraph("py -m uvicorn main:app --reload --port 8000", style="Intense Quote")
doc.add_paragraph(
    "On first start the SQLite database (backend/data/news.db) is created and "
    "seeded automatically from the bundled corpus of 135 articles. Optionally "
    "set the NEWSAPI_KEY environment variable and call POST /api/refresh to "
    "pull fresh headlines. For the strongest semantic quality, additionally "
    "install sentence-transformers and faiss-cpu; otherwise the built-in "
    "TF-IDF fallback is used automatically."
)
doc.add_heading("Frontend (Vite dev server, port 5173)", level=2)
doc.add_paragraph("cd frontend", style="Intense Quote")
doc.add_paragraph("npm install", style="Intense Quote")
doc.add_paragraph("npm run dev", style="Intense Quote")
doc.add_paragraph(
    "Open http://localhost:5173 — the dev server proxies /api requests to the "
    "backend on port 8000."
)

doc.add_heading("12. Key Takeaways", level=1)
bullets(doc, [
    "This is a real hybrid search system designed specifically for financial news, not just a search box.",
    "It is more powerful than keyword-only search because it understands synonyms and meaning.",
    "It is more precise than semantic-only search because it keeps lexical signals in the ranking.",
    "The architecture is modular, explainable and practical to demonstrate end-to-end: React UI → FastAPI → hybrid engine → SQLite.",
])

doc.save(OUT)
print("Wrote", OUT)
