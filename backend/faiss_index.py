"""
faiss_index.py
==============
Cosine-similarity vector index.

Primary : FAISS IndexFlatIP — exact inner product; on L2-normalised unit
          vectors this equals cosine similarity (the correct metric for
          sentence embeddings, unlike IndexFlatL2 / Euclidean distance).
Fallback: a numpy matrix index with the identical add()/search() API, used
          when faiss-cpu is not installed. For a corpus of a few hundred to
          a few thousand articles the brute-force matmul is effectively
          instant, so behaviour is indistinguishable in the demo.
"""

from __future__ import annotations

import numpy as np

try:
    import faiss  # type: ignore
    _HAS_FAISS = True
except ImportError:
    faiss = None  # type: ignore
    _HAS_FAISS = False


def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """Return an L2-normalised copy; handles zero vectors safely."""
    v = vectors.astype(np.float32)
    norms = np.linalg.norm(v, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    return v / norms


class FaissIndex:
    """Cosine-similarity index (FAISS IndexFlatIP or numpy fallback).

    All vectors are L2-normalised on insertion and at query time, so the
    inner product returned equals cosine similarity in [-1, 1].
    """

    def __init__(self, dimension: int):
        self.dimension = dimension
        if _HAS_FAISS:
            self.index = faiss.IndexFlatIP(dimension)
            self._matrix = None
        else:
            self.index = None
            self._matrix = np.empty((0, dimension), dtype=np.float32)

    def add(self, embeddings: np.ndarray) -> None:
        normed = _l2_normalize(embeddings)
        if self.index is not None:
            self.index.add(normed)
        else:
            self._matrix = np.vstack([self._matrix, normed])

    def search(self, query_embedding: np.ndarray, k: int = 10) -> tuple[np.ndarray, np.ndarray]:
        """Return (similarities, indices), each of shape (1, k)."""
        q = _l2_normalize(
            query_embedding.reshape(1, -1) if query_embedding.ndim == 1
            else query_embedding
        )
        if self.index is not None:
            return self.index.search(q, k)

        sims = (self._matrix @ q.T).ravel()
        k = min(k, len(sims))
        order = np.argsort(sims)[::-1][:k]
        return sims[order].reshape(1, -1), order.reshape(1, -1)

    @property
    def ntotal(self) -> int:
        if self.index is not None:
            return self.index.ntotal
        return len(self._matrix)

    @property
    def backend(self) -> str:
        return "faiss" if self.index is not None else "numpy"
