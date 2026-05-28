from __future__ import annotations

import sqlite3
import threading
import time


class SeenStore:
    """Tracks already-processed deal keys so we never alert on the same deal twice.

    Thread-safe: the always-on bot runs polls on a worker thread (asyncio.to_thread)
    while command handlers touch the store on others, so we share one connection with
    check_same_thread=False and serialize access with a lock.
    """

    def __init__(self, path: str = "seen.db") -> None:
        self.path = path
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute("CREATE TABLE IF NOT EXISTS seen (key TEXT PRIMARY KEY, ts REAL)")
            self._conn.commit()

    def seen(self, key: str) -> bool:
        with self._lock:
            return self._conn.execute("SELECT 1 FROM seen WHERE key=?", (key,)).fetchone() is not None

    def mark(self, key: str) -> None:
        with self._lock:
            self._conn.execute("INSERT OR IGNORE INTO seen (key, ts) VALUES (?, ?)", (key, time.time()))
            self._conn.commit()

    def prune(self, max_age_days: int = 45) -> int:
        cutoff = time.time() - max_age_days * 86400
        with self._lock:
            cur = self._conn.execute("DELETE FROM seen WHERE ts < ?", (cutoff,))
            self._conn.commit()
            return cur.rowcount

    def count(self) -> int:
        with self._lock:
            return self._conn.execute("SELECT COUNT(*) FROM seen").fetchone()[0]

    def close(self) -> None:
        with self._lock:
            self._conn.close()
