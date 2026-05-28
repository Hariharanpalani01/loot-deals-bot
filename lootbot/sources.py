from __future__ import annotations

import logging
from datetime import datetime, timezone
from time import mktime

import feedparser
import requests

from .models import Deal
from .util import clean_text

log = logging.getLogger(__name__)

_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# Public Indian deal feeds verified live 2026-05. These curators aggregate loots,
# clearance and price mistakes across Amazon, Flipkart, Myntra, Ajio, Meesho, Croma, etc.
# dealsmagnet has the richest structured data (discount %, MRP, store) and is the workhorse.
FEEDS: list[tuple[str, str]] = [
    ("dealsmagnet", "https://www.dealsmagnet.com/feed/"),
    ("freekaamaal", "https://www.freekaamaal.com/feed/"),
    ("lootdeal", "https://lootdeal.in/feed/"),
    ("7knetwork", "https://www.7knetwork.com/feed/"),
    ("trickxpert", "https://trickxpert.com/feed/"),
]


def _published(entry) -> datetime | None:
    for attr in ("published_parsed", "updated_parsed"):
        t = entry.get(attr)
        if t:
            try:
                return datetime.fromtimestamp(mktime(t), tz=timezone.utc)
            except (ValueError, OverflowError):
                pass
    return None


def fetch_feed(name: str, url: str, timeout: int = 25) -> list[Deal]:
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as exc:
        log.warning("feed fetch failed [%s]: %s", name, exc)
        return []

    parsed = feedparser.parse(resp.content)
    deals: list[Deal] = []
    for e in parsed.entries:
        title = clean_text(e.get("title"))
        link = (e.get("link") or "").strip()
        if not title or not link:
            continue

        summary = e.get("summary", "") or ""
        content = e.get("content") or []
        if content:
            body = content[0].get("value", "") or ""
            if len(body) > len(summary):
                summary = body

        cats = [t.get("term", "") for t in e.get("tags", []) if t.get("term")]
        deals.append(
            Deal(
                title=title,
                url=link,
                source=name,
                summary=summary,
                published=_published(e),
                categories=cats,
                guid=(e.get("id") or e.get("guid") or link),
            )
        )
    log.info("fetched %d entries from %s", len(deals), name)
    return deals


def fetch_all(feeds: list[tuple[str, str]] | None = None) -> list[Deal]:
    deals: list[Deal] = []
    for name, url in feeds or FEEDS:
        deals.extend(fetch_feed(name, url))
    return deals
