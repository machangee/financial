"""
hybrid_search.py
================
Hybrid retrieval engine: BM25 lexical search + semantic vector search fused
with Reciprocal Rank Fusion (RRF) and a weighted score blend, plus:

- query-type classification (abstract / concrete / mixed) that shifts the
  lexical-vs-semantic weighting per query
- finance-aware query expansion (BM25 side only) and phrase normalization
- exponential recency boost favouring fresh articles
- "no information" detection so irrelevant queries return an empty list
  instead of noise

The corpus is loaded from SQLite (see database.py) and indexed once; call
`invalidate_engine()` after ingesting fresh news to trigger a rebuild.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any

import numpy as np

from bm25_engine import BM25Engine
from database import get_all_articles, init_db
from embeddings import encode_documents, encode_query, get_backend
from faiss_index import FaissIndex
from finance_terms import expand_query, normalize_query

logger = logging.getLogger(__name__)

# ── Tuning knobs ──────────────────────────────────────────────────────────────
RRF_K = 60
RECENCY_BOOST = 0.04
RECENCY_HALFLIFE = 48.0          # hours — favour this week's news
MIN_SCORE = 0.02
SEMANTIC_THRESHOLD_ST = 0.12     # sentence-transformer cosine floor
SEMANTIC_THRESHOLD_TFIDF = 0.05  # TF-IDF cosine runs lower for same relevance

# ── Query type patterns ───────────────────────────────────────────────────────
ABSTRACT_PATTERNS = re.compile(
    r"\b(impact|effect|consequence|outlook|forecast|trend|sentiment|"
    r"perspective|analysis|assessment|evaluation|comparison|relationship)\b",
    re.IGNORECASE,
)
CONCRETE_PATTERNS = re.compile(
    r"\b(price|value|amount|percentage|date|time|who|when|where|"
    r"how many|how much|number|specific|exact|precise)\b",
    re.IGNORECASE,
)

_engine: "HybridSearch | None" = None


def get_engine() -> "HybridSearch":
    global _engine
    if _engine is None:
        _engine = HybridSearch()
    return _engine


def invalidate_engine() -> None:
    """Force a rebuild on next get_engine() — call after ingesting news."""
    global _engine
    _engine = None


def _safe_norm(arr: np.ndarray) -> np.ndarray:
    mx = arr.max()
    return arr / mx if mx > 1e-6 else arr


def _rrf_scores(rank_lists: list[list[int]], n: int, k: int = RRF_K) -> np.ndarray:
    scores = np.zeros(n)
    for ranked in rank_lists:
        for rank, idx in enumerate(ranked):
            if 0 <= idx < n:
                scores[idx] += 1.0 / (k + rank + 1)
    return scores


def _classify_query(query: str) -> str:
    has_abstract = bool(ABSTRACT_PATTERNS.search(query))
    has_concrete = bool(CONCRETE_PATTERNS.search(query))
    if has_abstract and not has_concrete:
        return "abstract"
    if has_concrete and not has_abstract:
        return "concrete"
    return "mixed"


class HybridSearch:
    """Build once; call search() many times."""

    def __init__(self):
        init_db()
        self.articles: list[dict[str, Any]] = get_all_articles()
        self.docs = [a.get("text") or "" for a in self.articles]
        self.titles = [a.get("title") or "" for a in self.articles]
        self._n = len(self.docs)
        if self._n == 0:
            logger.warning("No articles in the database — search will return nothing.")
            return

        logger.info("Encoding %d documents…", self._n)
        self._embeddings = encode_documents(self.docs)
        self._sem_backend = get_backend()

        logger.info("Building vector index (dim=%d, backend=%s)…",
                    self._embeddings.shape[1], self._sem_backend)
        self._faiss = FaissIndex(self._embeddings.shape[1])
        self._faiss.add(self._embeddings)

        logger.info("Building BM25 index…")
        self._bm25 = BM25Engine(self.docs, titles=self.titles, title_boost=3)

        self._recency = self._precompute_recency()
        logger.info("HybridSearch ready — %d docs indexed.", self._n)

    # ── index-time helpers ───────────────────────────────────────────────────
    def _precompute_recency(self) -> np.ndarray:
        out = np.zeros(self._n)
        for i, a in enumerate(self.articles):
            h = a.get("hours_ago")
            if h is not None:
                out[i] = RECENCY_BOOST * math.exp(-h * math.log(2) / RECENCY_HALFLIFE)
        return out

    # ── query-time helpers ───────────────────────────────────────────────────
    def _semantic_scores(self, query: str) -> tuple[np.ndarray, list[int], float]:
        # The transformer understands clean natural language best; the TF-IDF
        # fallback is lexical, so it benefits from the expanded query instead.
        if self._sem_backend == "tfidf":
            q_text = expand_query(normalize_query(query))
        else:
            q_text = normalize_query(query)
        q_emb = encode_query(q_text)
        sims, idxs = self._faiss.search(q_emb, k=self._n)

        sem_scores = np.zeros(self._n)
        for idx, sim in zip(idxs[0], sims[0]):
            if 0 <= idx < self._n:
                sem_scores[idx] = float(sim)
        return sem_scores, idxs[0].tolist(), float(sem_scores.max())

    def _bm25_scores(self, query: str) -> tuple[np.ndarray, list[int]]:
        raw = self._bm25.search(expand_query(query))
        return raw, np.argsort(raw)[::-1].tolist()

    def _apply_filters(
        self,
        scores: np.ndarray,
        sources: list[str] | None,
        categories: list[str] | None,
        max_hours_ago: float | None,
    ) -> np.ndarray:
        mask = np.ones(self._n, dtype=bool)
        for i, a in enumerate(self.articles):
            if sources and a.get("source") not in sources:
                mask[i] = False
            if categories and a.get("category") not in categories:
                mask[i] = False
            if max_hours_ago is not None:
                h = a.get("hours_ago")
                if h is None or h > max_hours_ago:
                    mask[i] = False
        scores[~mask] = -1.0
        return scores

    def _has_information(self, max_semantic: float, bm25_scores: np.ndarray) -> tuple[bool, str]:
        if self._n == 0:
            return False, "No documents indexed"
        threshold = (SEMANTIC_THRESHOLD_TFIDF if self._sem_backend == "tfidf"
                     else SEMANTIC_THRESHOLD_ST)
        if max_semantic < threshold and bm25_scores.max() < 0.1:
            return False, (
                f"No relevant content (max semantic {max_semantic:.3f}, "
                f"max BM25 {bm25_scores.max():.3f})"
            )
        return True, "Information exists"

    # ── public API ───────────────────────────────────────────────────────────
    def search(
        self,
        query: str,
        k: int = 10,
        sources: list[str] | None = None,
        categories: list[str] | None = None,
        max_hours_ago: float | None = None,
        use_recency_boost: bool = True,
    ) -> list[dict]:
        if not query.strip() or self._n == 0:
            return []

        query_type = _classify_query(query)
        sem_scores, sem_ranked, max_semantic = self._semantic_scores(query)
        bm25_raw, bm25_ranked = self._bm25_scores(query)

        has_info, reason = self._has_information(max_semantic, bm25_raw)
        if not has_info:
            logger.info("No relevant information: %s", reason)
            return []

        # ── Fusion: RRF + weighted blend, adapted to query type ─────────────
        rrf = _rrf_scores([sem_ranked, bm25_ranked], n=self._n)

        if query_type == "abstract":
            sem_weight, bm25_weight = 0.75, 0.25
        elif query_type == "concrete":
            sem_weight, bm25_weight = 0.40, 0.60
        else:
            sem_weight, bm25_weight = 0.60, 0.40

        blend = sem_weight * _safe_norm(sem_scores) + bm25_weight * _safe_norm(bm25_raw)
        final = 0.7 * _safe_norm(rrf) + 0.3 * blend

        if use_recency_boost:
            final = final + self._recency

        final = self._apply_filters(final, sources, categories, max_hours_ago)

        order = np.argsort(final)[::-1]
        if len(order) == 0 or final[order[0]] < MIN_SCORE:
            return []

        results: list[dict] = []
        for idx in order:
            if len(results) >= k:
                break
            score = float(final[idx])
            if score < MIN_SCORE:
                break
            a = self.articles[idx]
            results.append({
                "title": a.get("title", ""),
                "text": a.get("text", ""),
                "source": a.get("source", ""),
                "url": a.get("url", ""),
                "category": a.get("category", ""),
                "published": a.get("published", ""),
                "hours_ago": a.get("hours_ago"),
                "score": round(score, 4),
                "semantic_score": round(float(sem_scores[idx]), 4),
                "bm25_score": round(float(bm25_raw[idx]), 4),
            })

        return results

    # ── metadata ─────────────────────────────────────────────────────────────
    @property
    def available_sources(self) -> list[str]:
        return sorted({a.get("source", "") for a in self.articles if a.get("source")})

    @property
    def available_categories(self) -> list[str]:
        return sorted({a.get("category", "") for a in self.articles if a.get("category")})

    @property
    def doc_count(self) -> int:
        return self._n

    @property
    def semantic_backend(self) -> str:
        return getattr(self, "_sem_backend", "none")
