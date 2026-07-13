"""
main.py
=======
FastAPI application for the Financial News Search & Insight Engine.

Endpoints
---------
GET  /api/health          — liveness + engine/backend info
GET  /api/stats           — corpus size, sources, categories, last fetch
GET  /api/search          — hybrid search (q, k, sources, categories, max_hours)
POST /api/refresh         — fetch fresh news from NewsAPI and rebuild the index

Run with:  uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from database import get_stats, init_db
from finance_terms import expand_query, get_related_terms
from hybrid_search import _classify_query as classify_query
from hybrid_search import get_engine, invalidate_engine
from news import fetch_news

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    get_engine()  # build indexes up front so the first query is fast
    yield


app = FastAPI(
    title="Financial News Search & Insight Engine",
    description="Hybrid BM25 + semantic retrieval over a curated financial news corpus.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    engine = get_engine()
    return {
        "status": "ok",
        "documents": engine.doc_count,
        "semantic_backend": engine.semantic_backend,
    }


@app.get("/api/stats")
def stats():
    engine = get_engine()
    db = get_stats()
    return {
        "articles": db["articles"],
        "sources": engine.available_sources,
        "categories": engine.available_categories,
        "last_fetched": db["last_fetched"],
        "semantic_backend": engine.semantic_backend,
    }


@app.get("/api/search")
def search(
    q: str = Query(..., min_length=1, max_length=300, description="Search query"),
    k: int = Query(10, ge=1, le=50, description="Max results"),
    sources: str | None = Query(None, description="Comma-separated source filter"),
    categories: str | None = Query(None, description="Comma-separated category filter"),
    max_hours: float | None = Query(None, ge=0, description="Only articles newer than this"),
    recency_boost: bool = Query(True, description="Boost fresh articles"),
):
    engine = get_engine()
    source_list = [s.strip() for s in sources.split(",") if s.strip()] if sources else None
    category_list = [c.strip() for c in categories.split(",") if c.strip()] if categories else None

    results = engine.search(
        q,
        k=k,
        sources=source_list,
        categories=category_list,
        max_hours_ago=max_hours,
        use_recency_boost=recency_boost,
    )
    return {
        "query": q,
        "query_type": classify_query(q),
        "expanded_query": expand_query(q),
        "related_terms": get_related_terms(q),
        "total": len(results),
        "results": results,
    }


@app.post("/api/refresh")
def refresh():
    try:
        added = fetch_news()
    except Exception as exc:
        logger.exception("News refresh failed")
        raise HTTPException(status_code=502, detail=f"News fetch failed: {exc}") from exc
    invalidate_engine()
    engine = get_engine()
    return {"added": added, "documents": engine.doc_count}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
