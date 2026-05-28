from __future__ import annotations

import logging
from dataclasses import dataclass, field

from .classify import classify
from .config import Config
from .filters import passes
from .models import Deal
from .sources import fetch_all
from .storage import SeenStore

log = logging.getLogger(__name__)


@dataclass
class PollResult:
    fetched: int = 0
    new: int = 0
    passed: list[Deal] = field(default_factory=list)


def collect_new_deals(cfg: Config, store: SeenStore) -> PollResult:
    """Fetch all feeds, classify + filter the unseen ones, return deals to send.

    Dropped and overflow deals are marked seen here. Passed deals are returned
    UNMARKED so the caller can mark them only after a successful send.
    """
    fetched = fetch_all()
    passed: list[Deal] = []
    new = 0
    for deal in fetched:
        if store.seen(deal.key):
            continue
        new += 1
        classify(deal)
        ok, reason = passes(deal, cfg)
        if ok:
            passed.append(deal)
        else:
            log.debug("drop [%s] %s", reason, deal.title[:70])
            store.mark(deal.key)

    passed.sort(key=lambda d: d.score, reverse=True)
    for deal in passed[cfg.max_per_run:]:
        store.mark(deal.key)  # overflow: skip this run, don't resurface

    return PollResult(fetched=len(fetched), new=new, passed=passed[: cfg.max_per_run])
