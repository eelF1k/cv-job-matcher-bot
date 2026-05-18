import asyncio
import random

import httpx
from fake_useragent import UserAgent
from tenacity import retry, stop_after_attempt, wait_exponential

_ua = UserAgent()


def _headers() -> dict[str, str]:
    return {
        "User-Agent": _ua.random,
        "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
    }


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
async def fetch_text(url: str, *, timeout: float = 30.0) -> str:
    await asyncio.sleep(random.uniform(2, 5))
    async with httpx.AsyncClient(headers=_headers(), follow_redirects=True, timeout=timeout) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
async def fetch_json(url: str, *, params: dict | None = None, timeout: float = 30.0) -> dict:
    await asyncio.sleep(random.uniform(2, 5))
    async with httpx.AsyncClient(headers=_headers(), follow_redirects=True, timeout=timeout) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()
