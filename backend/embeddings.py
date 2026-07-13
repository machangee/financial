"""
embeddings.py
=============
Sentence-embedding module with a graceful degradation path.

Preferred backend : sentence-transformers (finance-tuned model first, then
                    all-mpnet-base-v2, then all-MiniLM-L6-v2), cached to disk
                    keyed by an MD5 of the corpus.
Fallback backend  : an in-process TF-IDF vectorizer (pure numpy) used when
                    sentence-transformers / torch are not installed, so the
                    whole system stays runnable on a fresh machine without a
                    multi-GB model download. The fallback still returns
                    L2-normalised float32 vectors, so FAISS / numpy
                    inner-product search remains exact cosine similarity.

`get_backend()` reports which path is active so the ranking layer can adapt
its confidence thresholds.
"""

from __future__ import annotations

import hashlib
import logging
import math
import os
import pickle
from collections import Counter

import numpy as np

from bm25_engine import tokenize

logger = logging.getLogger(__name__)

_CACHE_DIR = os.environ.get("EMBED_CACHE_DIR", os.path.join(os.path.dirname(__file__), "cache", "embeddings"))
os.makedirs(_CACHE_DIR, exist_ok=True)

_MODEL_CANDIDATES = [
    "nickmuchi/finbert-tone-finetuned-finance-topic-detection",
    "sentence-transformers/all-mpnet-base-v2",
    "all-MiniLM-L6-v2",
]

try:
    from sentence_transformers import SentenceTransformer  # type: ignore
    _HAS_ST = True
except ImportError:
    SentenceTransformer = None  # type: ignore
    _HAS_ST = False

_model = None            # SentenceTransformer singleton
_tfidf: "TfidfEmbedder | None" = None
_backend = "tfidf"


class TfidfEmbedder:
    """Minimal TF-IDF vectorizer: sublinear TF, smoothed IDF, L2-normalised."""

    def __init__(self, docs: list[str]):
        doc_tokens = [tokenize(d) for d in docs]
        df: Counter[str] = Counter()
        for toks in doc_tokens:
            df.update(set(toks))
        self.vocab = {t: i for i, t in enumerate(sorted(df))}
        n = len(docs)
        self.idf = np.zeros(len(self.vocab), dtype=np.float32)
        for t, i in self.vocab.items():
            self.idf[i] = math.log((1 + n) / (1 + df[t])) + 1.0
        self._doc_tokens = doc_tokens

    def _vector(self, tokens: list[str]) -> np.ndarray:
        v = np.zeros(len(self.vocab), dtype=np.float32)
        for t, c in Counter(tokens).items():
            i = self.vocab.get(t)
            if i is not None:
                v[i] = (1.0 + math.log(c)) * self.idf[i]
        norm = np.linalg.norm(v)
        return v / norm if norm > 0 else v

    def encode_corpus(self) -> np.ndarray:
        return np.vstack([self._vector(toks) for toks in self._doc_tokens])

    def encode(self, text: str) -> np.ndarray:
        return self._vector(tokenize(text)).reshape(1, -1)

    @property
    def dim(self) -> int:
        return len(self.vocab)


def _get_model():
    global _model
    if _model is None:
        for name in _MODEL_CANDIDATES:
            try:
                logger.info("Loading embedding model: %s", name)
                _model = SentenceTransformer(name)
                logger.info("Model loaded: %s (dim=%d)", name,
                            _model.get_sentence_embedding_dimension())
                break
            except Exception as exc:
                logger.warning("Could not load %s: %s", name, exc)
        if _model is None:
            raise RuntimeError("No sentence-transformer model could be loaded.")
    return _model


def _cache_key(docs: list[str]) -> str:
    h = hashlib.md5()
    for d in docs:
        h.update(d.encode("utf-8", errors="replace"))
    return h.hexdigest()[:16]


def encode_documents(docs: list[str], use_cache: bool = True) -> np.ndarray:
    """Encode the corpus. Returns L2-normalised float32 (n_docs, dim)."""
    global _backend, _tfidf
    if not docs:
        raise ValueError("encode_documents received an empty list.")

    if _HAS_ST:
        try:
            cache_file = os.path.join(_CACHE_DIR, f"{_cache_key(docs)}.pkl")
            if use_cache and os.path.exists(cache_file):
                logger.info("Loading embeddings from cache: %s", cache_file)
                with open(cache_file, "rb") as f:
                    emb = pickle.load(f)
                _backend = "sentence-transformer"
                return emb.astype(np.float32)

            model = _get_model()
            emb = model.encode(
                docs, batch_size=64, show_progress_bar=False,
                convert_to_numpy=True, normalize_embeddings=True,
            ).astype(np.float32)
            if use_cache:
                with open(cache_file, "wb") as f:
                    pickle.dump(emb, f)
            _backend = "sentence-transformer"
            return emb
        except Exception as exc:
            logger.warning("Sentence-transformer path failed (%s); using TF-IDF fallback.", exc)

    logger.info("Encoding %d documents with TF-IDF fallback…", len(docs))
    _tfidf = TfidfEmbedder(docs)
    _backend = "tfidf"
    return _tfidf.encode_corpus()


def encode_query(query: str) -> np.ndarray:
    """Encode one query. Returns L2-normalised float32 (1, dim)."""
    if _backend == "sentence-transformer":
        emb = _get_model().encode(
            [query], convert_to_numpy=True, normalize_embeddings=True,
        )
        return emb.astype(np.float32)
    if _tfidf is None:
        raise RuntimeError("encode_documents() must be called before encode_query().")
    return _tfidf.encode(query)


def get_backend() -> str:
    return _backend
