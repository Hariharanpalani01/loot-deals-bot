# Loot 🤑

Aggregates public Indian e-commerce deal feeds, finds the **big loots**, and posts them to a Telegram group automatically.

- **Bot:** [@harmoni_loot_bot](https://t.me/harmoni_loot_bot) → posts to group **@harmoni_loot**
- **Runs:** free on GitHub Actions every ~15 min (no server, works even when your computer is off)
- **Sources:** dealsmagnet, freekaamaal, lootdeal.in, 7knetwork, trickxpert (public deal feeds covering Amazon, Flipkart, Myntra, Ajio, Meesho, Croma, BigBasket, etc.)

Each deal is auto-classified as **discount**, **loot**, **clearance**, or **price mistake**, then filtered before posting.

---

## Managing it (cloud mode)

Change what gets posted by editing [`config.json`](config.json) and pushing:

```bash
git commit -am "tune filters" && git push
```

The next scheduled run picks up the change. Common tweaks:

| Goal | Edit in `config.json` |
| --- | --- |
| Only bigger discounts | `"min_discount_pct": 70` |
| Only curator-tagged loots | remove `"discount"` from `"enabled_types"` |
| Specific stores only | `"sites": ["Amazon", "Flipkart"]` |
| Specific categories only | `"categories": ["electronics", "fashion"]` |
| Fewer posts per run | `"max_per_run": 10` |

Deal types for `enabled_types`: `discount`, `loot`, `clearance`, `price_mistake`.
Categories: `electronics`, `fashion`, `home_kitchen`, `beauty`, `grocery`, `baby_kids`.

**Check the runs:** the [Actions tab](../../actions) or `gh run list`.

---

## Running locally (optional)

Local mode adds **live filter commands** in Telegram, but only runs while your machine is on.

```bash
bash run.sh        # first run sets up the bot + starts it
```

Then DM the bot:

| Command | Does |
| --- | --- |
| `/status` | bot health + current filters |
| `/filters` | show current filters |
| `/enable <type>` · `/disable <type>` | toggle a deal type |
| `/setmindiscount <0-99>` | min % for a generic discount |
| `/setlootpct <0-99>` | discount size that counts as a loot |
| `/sites <all \| Amazon, Flipkart>` | restrict stores |
| `/categories <all \| electronics, ...>` | restrict categories |
| `/poll` | fetch & post right now |

Preview what *would* be posted, with no Telegram needed:

```bash
.venv/bin/python -m lootbot.dryrun
```

> Don't run local **and** cloud at the same time — both would post and you'd get duplicates.

---

## Set up your own copy

1. `bash setup.sh` — create a bot via @BotFather, then this wizard auto-detects your channel/group + admin id and writes `.env`.
2. `bash deploy.sh` — pushes to a public GitHub repo and runs it free on Actions 24/7.

`.env` (your token), `*.db`, and `.claude/` are gitignored and never pushed; the token is stored only as an encrypted GitHub Actions secret.
