"""Preview what the current filters would post — no Telegram token needed.

Run:  python -m lootbot.dryrun
Great for tuning config.json before going live.
"""

from __future__ import annotations

import logging
from collections import Counter

from .classify import classify
from .config import Config
from .filters import passes
from .formatter import format_deal
from .sources import fetch_all

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def main() -> int:
    cfg = Config.load()
    deals = fetch_all()
    print(f"\nFetched {len(deals)} deals from feeds.")

    kept = []
    drops: Counter[str] = Counter()
    for deal in deals:
        classify(deal)
        ok, reason = passes(deal, cfg)
        if ok:
            kept.append(deal)
        else:
            drops[reason] += 1
    kept.sort(key=lambda d: d.score, reverse=True)

    print(
        f"\n{len(kept)} would be SENT with current filters "
        f"(types={cfg.enabled_types}, min_discount={cfg.min_discount_pct}%, "
        f"loot_pct={cfg.loot_discount_pct}%)\n"
    )
    for deal in kept[: cfg.max_per_run]:
        print("─" * 64)
        print(format_deal(deal))
        print()

    print("─" * 64)
    print("Drop reasons:")
    for reason, n in drops.most_common():
        print(f"  {n:>4}  {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
