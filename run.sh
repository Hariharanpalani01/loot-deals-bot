#!/usr/bin/env bash
# One command to go live. First run sets everything up; later runs just start the bot.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "→ Creating virtual environment…"
  python3 -m venv .venv
fi

echo "→ Installing dependencies…"
./.venv/bin/pip install -q -r requirements-bot.txt

if [ ! -f .env ]; then
  echo "→ No .env yet — launching the setup wizard."
  ./.venv/bin/python -m lootbot.setup
fi

echo "→ Starting Loot Bot (Ctrl+C to stop)…"
exec ./.venv/bin/python -m lootbot.app
