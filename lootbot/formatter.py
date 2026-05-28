from __future__ import annotations

import html

from .models import Deal

TYPE_EMOJI = {"price_mistake": "🚨", "loot": "🔥", "clearance": "🧹", "discount": "🏷️"}
TYPE_LABEL = {
    "price_mistake": "PRICE MISTAKE",
    "loot": "LOOT",
    "clearance": "CLEARANCE",
    "discount": "DISCOUNT",
}
CATEGORY_LABEL = {
    "electronics": "Electronics",
    "fashion": "Fashion",
    "home_kitchen": "Home & Kitchen",
    "beauty": "Beauty",
    "grocery": "Grocery",
    "baby_kids": "Baby & Kids",
}


def _esc(s: str | None) -> str:
    return html.escape(s or "", quote=False)


def _inr(n: int) -> str:
    return f"₹{n:,}"


def format_deal(deal: Deal) -> str:
    ptype = deal.primary_type or "discount"
    header = f"{TYPE_EMOJI.get(ptype, '🏷️')} <b>{TYPE_LABEL.get(ptype, 'DEAL')}</b>"
    if deal.discount_pct:
        header += f" · {deal.discount_pct}% OFF"

    lines = [header, f"<b>{_esc(deal.title)}</b>"]

    if deal.price and deal.mrp and deal.mrp > deal.price:
        lines.append(
            f"💰 {_inr(deal.price)}  <s>{_inr(deal.mrp)}</s>  (save {_inr(deal.mrp - deal.price)})"
        )
    elif deal.price:
        lines.append(f"💰 {_inr(deal.price)}")

    meta = []
    if deal.site:
        meta.append(f"🛒 {_esc(deal.site)}")
    if deal.category:
        meta.append(f"📦 {CATEGORY_LABEL.get(deal.category, deal.category.title())}")
    if meta:
        lines.append(" · ".join(meta))

    lines.append(f'🔗 <a href="{html.escape(deal.url)}">Grab the deal →</a>')
    lines.append(f"<i>via {_esc(deal.source)}</i>")
    return "\n".join(lines)
