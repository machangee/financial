"""
news.py
=======
NewsAPI fetcher — ingests fresh articles into SQLite.

- Fetches business + technology + science headlines in one pass.
- Builds a rich `text` field (title + description + content snippet) so both
  BM25 and the embedder get ~3x more signal per document.
- Deduplicates by URL (both in-batch and against SQLite's UNIQUE constraint).
- Retries with backoff; falls back to the existing SQLite corpus on failure.
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone

import requests

from database import upsert_articles

logger = logging.getLogger(__name__)

API_KEY = os.environ.get("NEWSAPI_KEY", "fb9b3877fd7343139f88cdba7151414c")
PAGE_SIZE = 100
CATEGORIES = ["business", "technology", "science"]
_TIMEOUT = 10
_RETRIES = 3
_BACKOFF = 2


def _fetch_category(category: str) -> list[dict]:
    url = (
        "https://newsapi.org/v2/top-headlines"
        f"?category={category}&language=en"
        f"&pageSize={PAGE_SIZE}&apiKey={API_KEY}"
    )
    for attempt in range(_RETRIES):
        try:
            resp = requests.get(url, timeout=_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            if data.get("status") != "ok":
                logger.warning("NewsAPI non-ok status for %s: %s", category, data.get("message"))
                return []
            return data.get("articles") or []
        except requests.RequestException as exc:
            logger.warning("Attempt %d/%d failed (%s): %s", attempt + 1, _RETRIES, category, exc)
            if attempt < _RETRIES - 1:
                time.sleep(_BACKOFF)
    return []


def _build_text(article: dict) -> str:
    parts = [
        (article.get("title") or "").strip(),
        (article.get("description") or "").strip(),
        (article.get("content") or "").strip()[:300],
    ]
    return " ".join(p for p in parts if p)


def fetch_news(categories: list[str] = CATEGORIES) -> int:
    """Fetch fresh articles and store them in SQLite. Returns rows added."""
    records: list[dict] = []
    seen_urls: set[str] = set()
    now = datetime.now(timezone.utc).isoformat()

    for cat in categories:
        logger.info("Fetching category: %s", cat)
        articles = _fetch_category(cat)
        logger.info("  %d articles received", len(articles))

        for article in articles:
            url = (article.get("url") or "").strip()
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            text = _build_text(article)
            if len(text) < 20:
                continue

            records.append({
                "title": (article.get("title") or "").strip(),
                "source": (article.get("source") or {}).get("name", "Unknown"),
                "text": text,
                "url": url,
                "category": cat,
                "author": (article.get("author") or "").strip(),
                "published": article.get("publishedAt") or "",
                "fetched_at": now,
            })

    added = upsert_articles(records)
    logger.info("Ingested %d new articles (of %d fetched).", added, len(records))
    return added


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from database import init_db, get_stats
    init_db()
    print("Added:", fetch_news())
    print(get_stats())
