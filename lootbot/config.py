from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# The four loot categories the user filters on.
VALID_TYPES = ["discount", "loot", "clearance", "price_mistake"]


@dataclass
class Config:
    """Runtime filter settings. Persisted to config.json so admin bot commands can edit it live."""

    enabled_types: list[str] = field(default_factory=lambda: list(VALID_TYPES))
    min_discount_pct: int = 50          # generic discounts must beat this to be sent
    loot_discount_pct: int = 60         # a discount this big is auto-tagged a "loot"
    categories: list[str] = field(default_factory=list)   # empty = all categories
    sites: list[str] = field(default_factory=list)        # empty = all sites
    include_keywords: list[str] = field(default_factory=list)
    exclude_keywords: list[str] = field(default_factory=list)
    max_per_run: int = 25
    poll_minutes: int = 10

    _path: str = field(default="config.json", repr=False)

    @classmethod
    def load(cls, path: str | None = None) -> "Config":
        path = path or os.getenv("CONFIG_PATH", "config.json")
        data: dict = {}
        p = Path(path)
        if p.exists():
            data = json.loads(p.read_text() or "{}")
        names = {f.name for f in fields(cls) if not f.name.startswith("_")}
        cfg = cls(**{k: v for k, v in data.items() if k in names})
        cfg._path = str(path)
        return cfg

    def save(self) -> None:
        data = {f.name: getattr(self, f.name) for f in fields(self) if not f.name.startswith("_")}
        Path(self._path).write_text(json.dumps(data, indent=2) + "\n")


@dataclass
class Settings:
    """Secrets / environment-derived config (never persisted)."""

    bot_token: str
    channel_id: str
    admin_ids: set[int]
    db_path: str

    @classmethod
    def load(cls) -> "Settings":
        raw_admins = os.getenv("ADMIN_IDS", "").replace(" ", "")
        return cls(
            bot_token=os.getenv("BOT_TOKEN", ""),
            channel_id=os.getenv("CHANNEL_ID", ""),
            admin_ids={int(x) for x in raw_admins.split(",") if x},
            db_path=os.getenv("DB_PATH", "seen.db"),
        )
