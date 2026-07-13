"""
bm25_engine.py
==============
BM25Okapi wrapper with proper NLP pre-processing:

Weakness fixed → root cause
----------------------------
raw .split()          → punctuation poisons tokens ("bank," ≠ "bank")
no stopwords          → "the", "is", "a" inflate IDF and waste score budget
no stemming           → "declining" misses "decline"; "banks" misses "bank"
no title boost        → title is the most signal-dense field; weighting it
                         equally with body text wastes retrieval power
"""

from __future__ import annotations
import re
import string
from typing import List

import numpy as np
from rank_bm25 import BM25Okapi

# ── Stopwords ─────────────────────────────────────────────────────────────────
# Minimal set — we keep domain words that general NLP would wrongly strip
# (e.g. "down", "off", "up" matter in finance: "Fed up", "write-off").
_STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "was", "are", "were", "be", "been",
    "has", "have", "had", "will", "would", "could", "should", "may", "might",
    "this", "that", "these", "those", "it", "its", "as", "not", "no",
    "than", "then", "so", "if", "about", "after", "before", "between",
    "into", "through", "during", "over", "under", "also", "just", "more",
    "most", "some", "such", "said", "now", "can", "all", "one", "two",
    "three", "each", "very", "while", "which", "when", "where", "who",
    "how", "what", "their", "they", "them", "he", "she", "we", "our",
    "his", "her", "its", "my", "your",
})

# ── Lightweight stemmer ───────────────────────────────────────────────────────
# Avoids heavy NLTK/spaCy dependency while normalising the most common
# English inflections encountered in financial news.
_SUFFIXES: tuple[str, ...] = (
    "ings", "ing", "tions", "tion", "ments", "ment",
    "ness", "edly", "edly", "edly", "edly",
    "ies", "ed", "ly", "er", "est", "es", "s",
)


def _stem(word: str) -> str:
    for sfx in _SUFFIXES:
        if word.endswith(sfx) and len(word) - len(sfx) >= 3:
            return word[: -len(sfx)]
    return word


def tokenize(text: str, stem: bool = True) -> List[str]:
    """Lower-case → strip punctuation → remove stopwords → optional stem."""
    text = text.lower()
    # remove punctuation except hyphens inside words (e.g. "sell-off")
    text = re.sub(r"[^\w\s-]", " ", text)
    text = text.replace("-", " ")
    tokens = text.split()
    tokens = [t for t in tokens if t not in _STOPWORDS and len(t) > 1]
    if stem:
        tokens = [_stem(t) for t in tokens]
    return tokens


class BM25Engine:
    """
    Parameters
    ----------
    documents   : body-text strings (one per article)
    titles      : optional parallel title strings for field boosting
    title_boost : how many times title tokens are repeated (simulates field weight)
    """

    def __init__(
        self,
        documents: List[str],
        titles: List[str] | None = None,
        title_boost: int = 3,
    ):
        self._n = len(documents)

        if titles and len(titles) == self._n:
            tokenized = [
                tokenize(title) * title_boost + tokenize(doc)
                for title, doc in zip(titles, documents)
            ]
        else:
            tokenized = [tokenize(doc) for doc in documents]

        self.bm25 = BM25Okapi(tokenized)

    def search(self, query: str) -> np.ndarray:
        """Return raw BM25 scores (length == number of indexed documents)."""
        tokens = tokenize(query)
        if not tokens:
            return np.zeros(self._n)
        return self.bm25.get_scores(tokens)
