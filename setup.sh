#!/usr/bin/env bash
# Re-run the setup wizard on its own (e.g. to reconnect a different bot/channel).
set -euo pipefail
cd "$(dirname "$0")"

[ -d .venv ] || python3 -m venv .venv
./.venv/bin/pip install -q -r requirements-bot.txt
exec ./.venv/bin/python -m lootbot.setup
