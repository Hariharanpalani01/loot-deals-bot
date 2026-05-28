from __future__ import annotations

import sqlite3
import time


class SeenStore:
    """Tracks already-processed deal keys so we never alert on the same deal twice."""

    def __init__(self, path: str = "seen.db") -> None:
        self.path = path
        self._conn = sqlite3.connect(path)
        self._conn.execute("CREATE TABLE IF NOT EXISTS seen (key TEXT PRIMARY KEY, ts REAL)")
        self._conn.commit()

    def seen(self, key: str) -> bool:
        return self._conn.execute("SELECT 1 FROM seen WHERE key=?", (key,)).fetchone() is not None

    def mark(self, key: str) -> None:
        self._conn.execute("INSERT OR IGNORE INTO seen (key, ts) VALUES (?, ?)", (key, time.time()))
        self._conn.commit()

    def prune(self, max_age_days: int = 45) -> int:
        cutoff = time.time() - max_age_days * 86400
        cur = self._conn.execute("DELETE FROM seen WHERE ts < ?", (cutoff,))
        self._conn.commit()
        return cur.rowcount

    def count(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM seen").fetchone()[0]

    def close(self) -> None:
        self._conn.close()
