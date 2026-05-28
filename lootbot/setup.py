"""First-time setup wizard.

Paste your bot token; this auto-detects your channel + admin id, writes .env,
and sends a test message. Run:  python -m lootbot.setup
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import requests

_API = "https://api.telegram.org/bot{token}/{method}"


def api(token: str, method: str, _http_timeout: int = 35, **params) -> dict:
    try:
        r = requests.get(_API.format(token=token, method=method), params=params, timeout=_http_timeout)
        return r.json()
    except (requests.RequestException, ValueError) as exc:
        return {"ok": False, "description": str(exc)}


def ask(msg: str) -> str:
    try:
        return input(msg).strip()
    except (EOFError, KeyboardInterrupt):
        print("\nSetup cancelled.")
        sys.exit(1)


def get_token() -> tuple[str, str]:
    print(
        "\nSTEP 1 — Create your bot\n"
        "  1. Open Telegram and message @BotFather\n"
        "  2. Send /newbot and follow the prompts\n"
        "  3. Copy the token it gives you (looks like 123456:ABC...)\n"
    )
    while True:
        token = ask("Paste your bot token here: ")
        if not token:
            continue
        res = api(token, "getMe")
        if res.get("ok"):
            bot = res["result"]
            print(f"  ✅ Connected to @{bot['username']}\n")
            return token, bot["username"]
        print(f"  ❌ That token didn't work ({res.get('description')}). Try again.\n")


def _drain(token: str) -> None:
    """Skip past any stale updates so we only react to fresh ones."""
    res = api(token, "getUpdates", offset=-1, _http_timeout=10)
    if res.get("ok") and res["result"]:
        api(token, "getUpdates", offset=res["result"][-1]["update_id"] + 1, _http_timeout=10)


def _scan(res: dict, key: str, chat_type: str):
    if not res.get("ok"):
        return None
    for upd in reversed(res["result"]):
        obj = upd.get(key)
        if obj and obj.get("chat", {}).get("type") == chat_type:
            return obj
    return None


def _conflict(res: dict) -> bool:
    if not res.get("ok") and res.get("error_code") == 409:
        print("\n  ⚠️  Another bot instance is already running and eating the updates.")
        print("      Stop it (Ctrl+C in the terminal running the bot), then run setup again.")
        return True
    return False


def _manual_channel(token: str) -> str:
    print("  Enter it manually — public channel = @username, private channel = numeric -100… id:")
    while True:
        raw = ask("  Channel @username or numeric id: ")
        if not raw:
            continue
        candidates = [raw]
        if not raw.startswith("@") and not raw.lstrip("-").isdigit():
            candidates.append("@" + raw)
        for cand in candidates:
            res = api(token, "getChat", chat_id=cand)
            if res.get("ok"):
                chat = res["result"]
                print(f"  ✅ Verified: {chat.get('title')} (id {chat['id']})\n")
                return cand
        print("  ❌ Telegram can't find that chat. Make sure the bot is an ADMIN there, then retry.\n")


def detect_channel(token: str, botname: str) -> str:
    print(
        "STEP 2 — Connect your channel\n"
        "  1. Create a Telegram channel (New Channel)\n"
        f"  2. Add @{botname} as an ADMINISTRATOR (with 'Post Messages' on)\n"
        "  3. Post any message in the channel (e.g. 'hi')\n"
    )
    ask("Press Enter once you've done all three… ")
    print("  Looking for your channel", end="", flush=True)
    for _ in range(10):
        res = api(token, "getUpdates", _http_timeout=10)
        if _conflict(res):
            break
        post = _scan(res, "channel_post", "channel")
        if post:
            chat = post["chat"]
            print(f"\n  ✅ Found channel: {chat.get('title')} (id {chat['id']})\n")
            return str(chat["id"])
        print(".", end="", flush=True)
        time.sleep(2)
    print("\n  ⚠️  Couldn't auto-detect the channel (is the bot an admin? did you post a message?)")
    return _manual_channel(token)


def detect_admin(token: str, botname: str) -> str:
    print(
        "STEP 3 — Identify you as admin (so you can change filters)\n"
        f"  Open a direct chat with @{botname} and send /start\n"
    )
    ask("Press Enter once you've sent /start to the bot… ")
    print("  Looking for your account", end="", flush=True)
    for _ in range(10):
        res = api(token, "getUpdates", _http_timeout=10)
        if _conflict(res):
            break
        msg = _scan(res, "message", "private")
        if msg:
            user = msg["from"]
            print(f"\n  ✅ Admin: {user.get('first_name', '')} (id {user['id']})\n")
            return str(user["id"])
        print(".", end="", flush=True)
        time.sleep(2)
    print("\n  ⚠️  Couldn't auto-detect your id.")
    return ask("  Enter your numeric Telegram id (from @userinfobot), or leave blank: ")


def write_env(token: str, channel: str, admin: str) -> None:
    Path(".env").write_text(
        f"BOT_TOKEN={token}\n"
        f"CHANNEL_ID={channel}\n"
        f"ADMIN_IDS={admin}\n"
        "CONFIG_PATH=config.json\n"
        "DB_PATH=seen.db\n"
    )
    print("  ✅ Saved settings to .env\n")


def send_test(token: str, channel: str) -> bool:
    res = api(
        token,
        "sendMessage",
        chat_id=channel,
        parse_mode="HTML",
        text="✅ <b>Loot Bot connected!</b>\nBig loots, clearance & price mistakes will drop here.",
    )
    if res.get("ok"):
        print("  ✅ Sent a test message — check your channel in Telegram!\n")
        return True
    print(f"  ⚠️  Couldn't post to the channel: {res.get('description')}\n")
    return False


def main() -> int:
    print("=" * 56)
    print("  🤑  LOOT BOT — setup wizard")
    print("=" * 56)
    token, botname = get_token()
    _drain(token)
    while True:
        channel = detect_channel(token, botname)
        if send_test(token, channel):
            break
        print("  Let's re-check the channel and try again.\n")
    admin = detect_admin(token, botname)
    write_env(token, channel, admin)
    print("🎉 Setup complete!  Start the bot any time with:  bash run.sh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
