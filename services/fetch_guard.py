"""Виявлення сторінок блокування (Djinni IP ban, captcha тощо)."""

from __future__ import annotations

import re

_BLOCK_MARKERS = (
    "has been blocked",
    "ip address",
    "magic@djinni.co",
    "please contact us",
    "captcha",
    "cf-browser-verification",
    "access denied",
    "too many requests",
    "заблоковано",
    "перевірте, що ви не робот",
)

_IP_BLOCK_RE = re.compile(
    r"your ip address[,\s]+[\d.]+[,\s]+has been blocked",
    re.IGNORECASE,
)


def is_blocked_page(text: str) -> bool:
    if not text or len(text.strip()) < 20:
        return False
    low = text.lower()
    if _IP_BLOCK_RE.search(text):
        return True
    hits = sum(1 for m in _BLOCK_MARKERS if m in low)
    return hits >= 2 or ("blocked" in low and "djinni" in low)


def blocked_site_message(url: str) -> str:
    site = "сайту"
    if "djinni.co" in url:
        site = "Djinni"
    return (
        f"🚫 {site} заблокував IP, з якого бот завантажує сторінки.\n\n"
        "Що робити:\n"
        "1️⃣ Запусти /scan — вакансія збережеться з RSS (без блокування).\n"
        "2️⃣ Потім знову /improve з тим самим URL.\n"
        "3️⃣ Або зміни IP/VPN на сервері, де працює бот."
    )
