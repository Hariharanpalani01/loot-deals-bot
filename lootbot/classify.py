from __future__ import annotations

import re

from .models import Deal
from .util import clean_text

# --- Site detection -------------------------------------------------------
# Canonical store -> substrings (domains, names, affiliate shorteners) that imply it.
SITES: dict[str, list[str]] = {
    "Amazon": ["amazon.in", "amazon", "amzn.to", "amzn.in", "amzn."],
    "Flipkart": ["flipkart.com", "flipkart", "fkrt.", "fktr.in", "dl.flipkart"],
    "Myntra": ["myntra.com", "myntra", "myntr.it"],
    "Ajio": ["ajio.com", "ajio"],
    "Meesho": ["meesho.com", "meesho"],
    "Croma": ["croma.com", "croma"],
    "Tata CLiQ": ["tatacliq.com", "tatacliq", "tata cliq", "tata-cliq"],
    "Reliance Digital": ["reliancedigital.in", "reliance digital", "reliancedigital"],
    "Nykaa": ["nykaa.com", "nykaa"],
    "JioMart": ["jiomart.com", "jiomart", "jio mart"],
    "Snapdeal": ["snapdeal.com", "snapdeal"],
    "FirstCry": ["firstcry.com", "firstcry"],
    "Pepperfry": ["pepperfry.com", "pepperfry"],
    "BigBasket": ["bigbasket.com", "bigbasket"],
    "Vijay Sales": ["vijaysales.com", "vijay sales", "vijaysales"],
    "Tata Neu": ["tataneu.com", "tata neu", "tataneu"],
    "Shopsy": ["shopsy.in", "shopsy"],
}

# --- Deal-type keywords ---------------------------------------------------
PRICE_MISTAKE_KW = [
    "price mistake", "pricing error", "price error", "mispriced",
    "price glitch", "glitch deal", "wrong price", "error price",
]
LOOT_KW = [
    "loot", " steal", "lowest ever", "lowest price", "all time low",
    "all-time low", "biggest loot", "best loot", "jackpot", "mega deal",
    "blockbuster", "bumper offer",
]
CLEARANCE_KW = [
    "clearance", "stock clearance", "liquidation", "warehouse sale",
    "closeout", "close out", "end of season", "end-of-season", "eoss",
    "blowout", "clearout",
]

# --- Category keywords (first match wins) ---------------------------------
CATEGORY_KW: dict[str, list[str]] = {
    "electronics": [
        "phone", "smartphone", "mobile", "laptop", "headphone", "earbud", "earphone",
        "tws", "airdopes", "charger", "smart tv", " tv ", "smartwatch", "smart watch",
        "tablet", "ssd", "hard disk", "pendrive", "monitor", "gaming", "camera",
        "router", "powerbank", "power bank", "speaker", "soundbar", "processor",
        "graphics card", "keyboard", "mouse", "printer", "neckband",
    ],
    "fashion": [
        "shoe", "footwear", "sneaker", "sandal", "slipper", "t-shirt", "tshirt",
        "jeans", "shirt", "trouser", "dress", "kurta", "kurti", "saree", "watch",
        "sunglass", "apparel", "clothing", "jacket", "hoodie", "innerwear", "lingerie",
        "backpack", "handbag", "wallet", "belt",
    ],
    "home_kitchen": [
        "mixer", "grinder", "cooker", "kitchen", "cookware", "bottle", "blanket",
        "pot ", "trolley", "furniture", "appliance", "bulb", " led ", "fan ",
        "refrigerator", "fridge", "washing machine", "microwave", "geyser", "iron ",
        "vacuum", "bedsheet", "mattress", "pillow", "container", "tawa", "pan ",
    ],
    "beauty": [
        "perfume", "beard", "shampoo", "serum", "cream", "lotion", "makeup",
        "lipstick", "handwash", "deodorant", "fragrance", "skincare", "facewash",
    ],
    "grocery": ["grocery", "atta", "basmati", "detergent", "soap", "dishwash", "floor cleaner"],
    "baby_kids": ["baby", "diaper", "newborn", "kids", "toys", "stroller"],
}

_PCT_RE = re.compile(r"(\d{1,3})\s*%\s*(?:off|discount|less)", re.I)
_OFFER_PRICE_RE = re.compile(r"(?:offer price|deal price|price)\s*(?:of\s*)?₹\s*([\d,]+)", re.I)
_MRP_RE = re.compile(r"\bMRP\s*:?\s*₹\s*([\d,]+)", re.I)
_STORE_RE = re.compile(r"offer store\s*:\s*([A-Za-z][A-Za-z .&'-]{1,30})", re.I)


def _match_site(haystack: str) -> str | None:
    h = haystack.lower()
    for site, tokens in SITES.items():
        if any(tok in h for tok in tokens):
            return site
    return None


def _to_int(s: str) -> int | None:
    try:
        return int(s.replace(",", ""))
    except (ValueError, AttributeError):
        return None


def detect_site(deal: Deal, text: str) -> str | None:
    m = _STORE_RE.search(text)
    if m:
        name = m.group(1).strip().rstrip(".")
        return _match_site(name) or name.title()
    for cat in deal.categories:
        site = _match_site(cat)
        if site:
            return site
    return _match_site(deal.url) or _match_site(text)


def parse_discount(text: str) -> int | None:
    vals = [int(v) for v in _PCT_RE.findall(text)]
    vals = [v for v in vals if 1 <= v <= 99]
    return max(vals) if vals else None


def parse_prices(text: str) -> tuple[int | None, int | None]:
    op = _OFFER_PRICE_RE.search(text)
    mrp = _MRP_RE.search(text)
    return (_to_int(op.group(1)) if op else None, _to_int(mrp.group(1)) if mrp else None)


def detect_category(text: str) -> str | None:
    h = f" {text.lower()} "
    for category, kws in CATEGORY_KW.items():
        if any(kw in h for kw in kws):
            return category
    return None


def classify_types(text: str, discount_pct: int | None) -> list[str]:
    h = text.lower()
    types: list[str] = []
    if any(k in h for k in PRICE_MISTAKE_KW):
        types.append("price_mistake")
    if any(k in h for k in LOOT_KW):
        types.append("loot")
    if any(k in h for k in CLEARANCE_KW):
        types.append("clearance")
    if discount_pct is not None:
        types.append("discount")
    return types


_TYPE_PRIORITY = ["price_mistake", "loot", "clearance", "discount"]
_TYPE_BONUS = {"price_mistake": 45, "loot": 25, "clearance": 10, "discount": 0}


def classify(deal: Deal) -> Deal:
    text = f"{deal.title}. {clean_text(deal.summary)} {' '.join(deal.categories)}"

    discount = parse_discount(text)
    price, mrp = parse_prices(text)
    if discount is None and price and mrp and mrp > price:
        discount = round((mrp - price) / mrp * 100)

    deal.discount_pct = discount
    deal.price = price
    deal.mrp = mrp
    deal.site = detect_site(deal, text)
    deal.category = detect_category(text)
    deal.types = classify_types(text, discount)
    deal.primary_type = next((t for t in _TYPE_PRIORITY if t in deal.types), None)

    bonus = max((_TYPE_BONUS[t] for t in deal.types), default=0)
    deal.score = (discount or 0) + bonus
    return deal
