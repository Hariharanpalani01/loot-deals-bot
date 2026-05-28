#!/usr/bin/env bash
# Optional: deploy as a FREE always-on poller on GitHub Actions (runs every ~15 min
# even when your Mac is off). Needs: `gh` logged in, and .env already created.
# Usage:  bash deploy.sh [repo-name]
set -euo pipefail
cd "$(dirname "$0")"

command -v gh >/dev/null || { echo "GitHub CLI (gh) not installed → https://cli.github.com"; exit 1; }
[ -f .env ] || { echo "No .env — run 'bash setup.sh' first."; exit 1; }

# shellcheck disable=SC1091
set -a; source .env; set +a
: "${BOT_TOKEN:?BOT_TOKEN missing in .env}"
: "${CHANNEL_ID:?CHANNEL_ID missing in .env}"

gh auth status >/dev/null 2>&1 || gh auth login

REPO_NAME="${1:-loot-bot}"

git rev-parse --git-dir >/dev/null 2>&1 || git init -q
git add -A
git diff --cached --quiet || git -c user.name="loot-bot" -c user.email="loot@localhost" commit -qm "Deploy loot bot"

# Public repo => unlimited free GitHub Actions minutes (private is capped at 2000/mo,
# which a 15-min cron exceeds). Nothing sensitive is committed: the token lives in an
# encrypted Actions secret, and .env / seen.db are gitignored.
echo "→ Creating PUBLIC repo '$REPO_NAME' and pushing… (token stays a secret, .env is gitignored)"
gh repo create "$REPO_NAME" --public --source=. --push

echo "→ Setting Actions secrets…"
gh secret set BOT_TOKEN  --body "$BOT_TOKEN"
gh secret set CHANNEL_ID --body "$CHANNEL_ID"

echo "→ Triggering a first run…"
gh workflow run "Loot poller" >/dev/null 2>&1 || true

echo "✅ Deployed. It now polls every ~15 min for free. Watch runs with:  gh run watch"
