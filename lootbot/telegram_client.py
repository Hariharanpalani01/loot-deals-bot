from __future__ import annotations

import logging
import time

import requests

log = logging.getLogger(__name__)

_API = "https://api.telegram.org/bot{token}/{method}"


def send_message(token: str, chat_id: str, text: str, *, timeout: int = 20, retries: int = 2) -> bool:
    """Send one HTML message to a chat/channel. Handles 429 rate limits."""
    url = _API.format(token=token, method="sendMessage")
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    for _ in range(retries + 1):
        try:
            resp = requests.post(url, json=payload, timeout=timeout)
        except requests.RequestException as exc:
            log.warning("telegram network error: %s", exc)
            time.sleep(2)
            continue

        if resp.status_code == 200:
            return True
        if resp.status_code == 429:
            wait = resp.json().get("parameters", {}).get("retry_after", 3)
            log.warning("rate limited; sleeping %ss", wait)
            time.sleep(wait + 1)
            continue
        log.error("telegram send failed [%s]: %s", resp.status_code, resp.text[:200])
        if 400 <= resp.status_code < 500:
            return False  # bad request won't be fixed by retrying
        time.sleep(2)
    return False
