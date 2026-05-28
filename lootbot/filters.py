from __future__ import annotations

from .config import Config
from .models import Deal
from .util import clean_text

_STRONG = {"loot", "clearance", "price_mistake"}


def passes(deal: Deal, cfg: Config) -> tuple[bool, str]:
    """Decide whether a classified deal should be sent. Returns (ok, reason)."""
    text = f"{deal.title} {clean_text(deal.summary)}".lower()

    if cfg.exclude_keywords and any(k.lower() in text for k in cfg.exclude_keywords):
        return False, "excluded keyword"
    if cfg.include_keywords and not any(k.lower() in text for k in cfg.include_keywords):
        return False, "missing include keyword"

    if cfg.sites:
        if (deal.site or "").lower() not in {s.lower() for s in cfg.sites}:
            return False, "site filtered out"

    if cfg.categories and (deal.category or "") not in cfg.categories:
        return False, "category filtered out"

    enabled = set(cfg.enabled_types)
    matched = [t for t in deal.types if t in enabled]

    # Human-curated strong signals (loot / clearance / price mistake) always pass.
    if any(t in _STRONG for t in matched):
        return True, "ok"

    # A discount big enough is itself a loot.
    if (deal.discount_pct or 0) >= cfg.loot_discount_pct and "loot" in enabled:
        return True, "ok"

    # Otherwise it's only a generic discount: must clear the minimum threshold.
    if "discount" in matched:
        if (deal.discount_pct or 0) >= cfg.min_discount_pct:
            return True, "ok"
        return False, "discount below min %"

    return False, "no enabled deal type / below thresholds"
