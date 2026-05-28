from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Deal:
    # Raw fields from the feed
    title: str
    url: str
    source: str
    summary: str = ""
    published: Optional[datetime] = None
    categories: list[str] = field(default_factory=list)
    guid: str = ""

    # Enriched by the classifier
    site: Optional[str] = None            # Amazon, Flipkart, Myntra, ...
    types: list[str] = field(default_factory=list)   # any of discount/loot/clearance/price_mistake
    primary_type: Optional[str] = None
    discount_pct: Optional[int] = None
    price: Optional[int] = None
    mrp: Optional[int] = None
    category: Optional[str] = None        # electronics, fashion, home_kitchen, ...
    score: int = 0

    @property
    def key(self) -> str:
        """Stable dedup key across runs."""
        basis = self.guid or self.url or self.title
        return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:20]
