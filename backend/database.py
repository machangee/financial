"""
database.py
===========
SQLite persistence layer for the Financial News Search Engine.

Schema
------
articles(
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT,
    source      TEXT,
    text        TEXT,        -- title + description + content snippet (search field)
    url         TEXT UNIQUE, -- deduplication key
    category    TEXT,
    author      TEXT,
    published   TEXT,        -- ISO-8601 UTC timestamp from the news source
    fetched_at  TEXT         -- ISO-8601 UTC timestamp of ingestion
)

`hours_ago` is computed at read time from `published`, so recency is always
accurate no matter how old the stored snapshot is.
"""

from __future__ import annotations

import csv
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

DB_PATH = os.environ.get("NEWS_DB_PATH", os.path.join(os.path.dirname(__file__), "data", "news.db"))
SEED_CSV = os.path.join(os.path.dirname(__file__), "data", "news.csv")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT 'Unknown',
    text        TEXT NOT NULL,
    url         TEXT NOT NULL UNIQUE,
    category    TEXT NOT NULL DEFAULT 'business',
    author      TEXT DEFAULT '',
    published   TEXT DEFAULT '',
    fetched_at  TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_articles_category  ON articles(category);
CREATE INDEX IF NOT EXISTS idx_articles_source    ON articles(source);
CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published);
"""


def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the schema and seed from the bundled CSV corpus if empty."""
    with _connect() as conn:
        conn.executescript(_SCHEMA)
        (count,) = conn.execute("SELECT COUNT(*) FROM articles").fetchone()
    if count == 0 and os.path.exists(SEED_CSV):
        seed_from_csv(SEED_CSV)


def seed_from_csv(path: str) -> int:
    """Load the bundled news.csv snapshot into SQLite (idempotent on URL)."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    records = [
        {
            "title": r.get("title", "").strip(),
            "source": r.get("source", "Unknown").strip() or "Unknown",
            "text": r.get("text", "").strip(),
            "url": r.get("url", "").strip(),
            "category": r.get("category", "business").strip() or "business",
            "author": r.get("author", "").strip(),
            "published": r.get("published", "").strip(),
            "fetched_at": r.get("fetched_at", "").strip(),
        }
        for r in rows
        if r.get("url") and r.get("title")
    ]
    return upsert_articles(records)


def upsert_articles(records: list[dict[str, Any]]) -> int:
    """Insert articles, skipping URLs already stored. Returns rows added."""
    if not records:
        return 0
    added = 0
    with _connect() as conn:
        for r in records:
            cur = conn.execute(
                """INSERT OR IGNORE INTO articles
                   (title, source, text, url, category, author, published, fetched_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    r.get("title", ""), r.get("source", "Unknown"), r.get("text", ""),
                    r.get("url", ""), r.get("category", "business"),
                    r.get("author", ""), r.get("published", ""), r.get("fetched_at", ""),
                ),
            )
            added += cur.rowcount
    return added


def _hours_ago(published: str) -> float | None:
    if not published:
        return None
    try:
        pub = datetime.fromisoformat(published.replace("Z", "+00:00"))
        return round((datetime.now(timezone.utc) - pub).total_seconds() / 3600, 1)
    except ValueError:
        return None


def get_all_articles() -> list[dict[str, Any]]:
    """Return the full corpus, newest first, with computed hours_ago."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM articles ORDER BY published DESC, id DESC"
        ).fetchall()
    out = []
    for row in rows:
        d = dict(row)
        d["hours_ago"] = _hours_ago(d.get("published", ""))
        out.append(d)
    return out


def get_stats() -> dict[str, Any]:
    with _connect() as conn:
        (count,) = conn.execute("SELECT COUNT(*) FROM articles").fetchone()
        sources = [r[0] for r in conn.execute(
            "SELECT DISTINCT source FROM articles ORDER BY source").fetchall()]
        categories = [r[0] for r in conn.execute(
            "SELECT DISTINCT category FROM articles ORDER BY category").fetchall()]
        last = conn.execute(
            "SELECT MAX(fetched_at) FROM articles").fetchone()[0]
    return {
        "articles": count,
        "sources": sources,
        "categories": categories,
        "last_fetched": last,
    }


if __name__ == "__main__":
    init_db()
    print(get_stats())
