"""One-shot poller for the free GitHub Actions cron deploy.

Fetches feeds, sends new filtered deals to the channel, then exits.
Run with:  python -m lootbot.run_once
"""

from __future__ import annotations

import logging
import sys

from .config import Config, Settings
from .engine import collect_new_deals
from .formatter import format_deal
from .storage import SeenStore
from .telegram_client import send_message

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("lootbot.run_once")


def main() -> int:
    settings = Settings.load()
    if not settings.bot_token or not settings.channel_id:
        log.error("BOT_TOKEN and CHANNEL_ID must be set")
        return 1

    cfg = Config.load()
    store = SeenStore(settings.db_path)
    try:
        result = collect_new_deals(cfg, store)
        log.info("fetched=%d new=%d passed=%d", result.fetched, result.new, len(result.passed))
        sent = 0
        for deal in result.passed:
            if send_message(settings.bot_token, settings.channel_id, format_deal(deal)):
                store.mark(deal.key)
                sent += 1
            else:
                log.warning("send failed (retry next run): %s", deal.title[:60])
        store.prune()
        log.info("done; sent %d deals", sent)
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
