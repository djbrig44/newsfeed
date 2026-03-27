"""SQLite deduplication layer — tracks seen article URLs."""

import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "seen_links.db")


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS seen_links (
            url TEXT PRIMARY KEY,
            seen_at TEXT NOT NULL
        )"""
    )
    conn.commit()
    return conn


def is_seen(url: str) -> bool:
    """Check if a URL has already been processed."""
    conn = _get_conn()
    row = conn.execute("SELECT 1 FROM seen_links WHERE url = ?", (url,)).fetchone()
    conn.close()
    return row is not None


def mark_seen(url: str):
    """Record a URL as processed."""
    conn = _get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO seen_links (url, seen_at) VALUES (?, ?)",
        (url, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()


def purge_old(days: int = 30):
    """Remove records older than `days` days."""
    cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
    conn = _get_conn()
    deleted = conn.execute(
        "DELETE FROM seen_links WHERE seen_at < ?", (cutoff,)
    ).rowcount
    conn.commit()
    conn.close()
    if deleted:
        print(f"[storage] Purged {deleted} links older than {days} days")
