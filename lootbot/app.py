"""Always-on Telegram bot: polls feeds on a schedule and lets admins tune filters live.

Run with:  python -m lootbot.app
Needs the bot deps:  pip install -r requirements.txt -r requirements-bot.txt
"""

from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import Application, CommandHandler, ContextTypes

from .config import VALID_TYPES, Config, Settings
from .engine import collect_new_deals
from .formatter import CATEGORY_LABEL, format_deal
from .storage import SeenStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("lootbot.app")

settings = Settings.load()

HELP_TEXT = (
    "🤑 <b>Loot Bot</b> — Indian e-commerce loot alerts\n\n"
    "<b>View</b>\n"
    "/filters — show current filters\n"
    "/status — bot health & stats\n\n"
    "<b>Tune filters</b> (admins)\n"
    "/enable &lt;type&gt; · /disable &lt;type&gt;\n"
    "   types: discount, loot, clearance, price_mistake\n"
    "/setmindiscount &lt;0-99&gt; — min % for a generic discount\n"
    "/setlootpct &lt;0-99&gt; — discount size that counts as a loot\n"
    "/sites &lt;all | Amazon, Flipkart, ...&gt;\n"
    "/categories &lt;all | electronics, fashion, ...&gt;\n"
    "/poll — fetch & post right now"
)


def _is_admin(update: Update) -> bool:
    return bool(update.effective_user and update.effective_user.id in settings.admin_ids)


def _fmt_filters(cfg: Config) -> str:
    return (
        "<b>Current filters</b>\n"
        f"• Types: {', '.join(cfg.enabled_types) or 'none'}\n"
        f"• Min discount: {cfg.min_discount_pct}%\n"
        f"• Loot threshold: {cfg.loot_discount_pct}%\n"
        f"• Sites: {', '.join(cfg.sites) or 'all'}\n"
        f"• Categories: {', '.join(cfg.categories) or 'all'}\n"
        f"• Max/run: {cfg.max_per_run} · every {cfg.poll_minutes} min"
    )


async def poll_job(context: ContextTypes.DEFAULT_TYPE) -> int:
    cfg: Config = context.application.bot_data["cfg"]
    store: SeenStore = context.application.bot_data["store"]
    result = await asyncio.to_thread(collect_new_deals, cfg, store)
    log.info("poll fetched=%d new=%d passed=%d", result.fetched, result.new, len(result.passed))
    sent = 0
    for deal in result.passed:
        try:
            await context.bot.send_message(
                chat_id=settings.channel_id,
                text=format_deal(deal),
                parse_mode=ParseMode.HTML,
            )
            await asyncio.to_thread(store.mark, deal.key)
            sent += 1
            await asyncio.sleep(1)  # stay under Telegram rate limits
        except TelegramError as exc:
            log.warning("send failed: %s (%s)", deal.title[:60], exc)
    await asyncio.to_thread(store.prune)
    return sent


# --- command handlers -----------------------------------------------------
async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_html(HELP_TEXT)


async def cmd_filters(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_html(_fmt_filters(context.application.bot_data["cfg"]))


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cfg: Config = context.application.bot_data["cfg"]
    store: SeenStore = context.application.bot_data["store"]
    n = await asyncio.to_thread(store.count)
    await update.message.reply_html(f"✅ Running.\nTracking {n} seen deals.\n\n{_fmt_filters(cfg)}")


async def cmd_enable(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        return await update.message.reply_text("Admins only.")
    cfg: Config = context.application.bot_data["cfg"]
    if not context.args or context.args[0].lower() not in VALID_TYPES:
        return await update.message.reply_text(f"Usage: /enable <{' | '.join(VALID_TYPES)}>")
    t = context.args[0].lower()
    if t not in cfg.enabled_types:
        cfg.enabled_types.append(t)
        cfg.save()
    await update.message.reply_html(_fmt_filters(cfg))


async def cmd_disable(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        return await update.message.reply_text("Admins only.")
    cfg: Config = context.application.bot_data["cfg"]
    if not context.args or context.args[0].lower() not in VALID_TYPES:
        return await update.message.reply_text(f"Usage: /disable <{' | '.join(VALID_TYPES)}>")
    t = context.args[0].lower()
    if t in cfg.enabled_types:
        cfg.enabled_types.remove(t)
        cfg.save()
    await update.message.reply_html(_fmt_filters(cfg))


async def _set_pct(update: Update, context: ContextTypes.DEFAULT_TYPE, attr: str, cmd: str) -> None:
    if not _is_admin(update):
        return await update.message.reply_text("Admins only.")
    cfg: Config = context.application.bot_data["cfg"]
    try:
        val = max(0, min(99, int(context.args[0])))
    except (IndexError, ValueError):
        return await update.message.reply_text(f"Usage: /{cmd} <0-99>")
    setattr(cfg, attr, val)
    cfg.save()
    await update.message.reply_html(_fmt_filters(cfg))


async def cmd_setmindiscount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _set_pct(update, context, "min_discount_pct", "setmindiscount")


async def cmd_setlootpct(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _set_pct(update, context, "loot_discount_pct", "setlootpct")


async def cmd_sites(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        return await update.message.reply_text("Admins only.")
    cfg: Config = context.application.bot_data["cfg"]
    arg = " ".join(context.args).strip()
    cfg.sites = [] if arg.lower() in ("", "all", "none") else [s.strip() for s in arg.split(",") if s.strip()]
    cfg.save()
    await update.message.reply_html(_fmt_filters(cfg))


async def cmd_categories(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        return await update.message.reply_text("Admins only.")
    cfg: Config = context.application.bot_data["cfg"]
    arg = " ".join(context.args).strip()
    if arg.lower() in ("", "all", "none"):
        cfg.categories = []
    else:
        wanted = [c.strip().lower() for c in arg.split(",") if c.strip()]
        valid = set(CATEGORY_LABEL)
        bad = [c for c in wanted if c not in valid]
        if bad:
            return await update.message.reply_text(
                f"Unknown category: {', '.join(bad)}\nValid: {', '.join(valid)}"
            )
        cfg.categories = wanted
    cfg.save()
    await update.message.reply_html(_fmt_filters(cfg))


async def cmd_poll(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        return await update.message.reply_text("Admins only.")
    await update.message.reply_text("Polling now…")
    sent = await poll_job(context)
    await update.message.reply_text(f"Done. Sent {sent} deal(s).")


def main() -> None:
    if not settings.bot_token or not settings.channel_id:
        raise SystemExit("BOT_TOKEN and CHANNEL_ID must be set (see .env.example)")

    cfg = Config.load()
    store = SeenStore(settings.db_path)

    app = Application.builder().token(settings.bot_token).build()
    app.bot_data["cfg"] = cfg
    app.bot_data["store"] = store

    handlers = {
        "start": cmd_help,
        "help": cmd_help,
        "filters": cmd_filters,
        "status": cmd_status,
        "enable": cmd_enable,
        "disable": cmd_disable,
        "setmindiscount": cmd_setmindiscount,
        "setlootpct": cmd_setlootpct,
        "sites": cmd_sites,
        "categories": cmd_categories,
        "poll": cmd_poll,
    }
    for name, fn in handlers.items():
        app.add_handler(CommandHandler(name, fn))

    interval = max(2, cfg.poll_minutes) * 60
    app.job_queue.run_repeating(poll_job, interval=interval, first=10)
    log.info("starting Loot Bot; polling every %d min", cfg.poll_minutes)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
