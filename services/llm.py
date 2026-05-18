"""Unified LLM client: Google Gemini (free tier) or OpenAI."""

from __future__ import annotations

import json
import re
from typing import Any

import structlog

from core.config import get_settings

logger = structlog.get_logger()


class LLMError(Exception):
    """Помилка виклику LLM."""


class LLMRateLimitError(LLMError):
    def __init__(self, message: str, *, retry_after_seconds: int | None = None) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


def parse_json_response(text: str) -> dict[str, Any]:
    """Parse JSON from model output (handles markdown fences)."""
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    return json.loads(cleaned)


def _wrap_llm_error(exc: Exception) -> Exception:
    msg = str(exc)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
        retry = None
        m = re.search(r"retry in (\d+)", msg, re.IGNORECASE)
        if m:
            retry = int(m.group(1))
        return LLMRateLimitError(
            "Ліміт Gemini API вичерпано. Зачекай хвилину або зміни GEMINI_MODEL.",
            retry_after_seconds=retry,
        )
    if isinstance(exc, (LLMError, RuntimeError, json.JSONDecodeError)):
        return exc
    raise LLMError(msg[:300]) from exc


async def complete_json(system: str, user: str, *, temperature: float = 0.2) -> dict[str, Any]:
    """Call configured LLM and return parsed JSON object."""
    settings = get_settings()
    provider = settings.llm_provider.lower()

    try:
        if provider == "gemini" and settings.gemini_api_key:
            raw = await _gemini_complete(system, user, temperature=temperature)
            return parse_json_response(raw)

        if provider == "openai" and settings.openai_api_key:
            raw = await _openai_complete(system, user, temperature=temperature)
            return parse_json_response(raw)

        if settings.gemini_api_key:
            raw = await _gemini_complete(system, user, temperature=temperature)
            return parse_json_response(raw)

        if settings.openai_api_key:
            raw = await _openai_complete(system, user, temperature=temperature)
            return parse_json_response(raw)

        raise RuntimeError(
            "LLM API key not configured. Set GEMINI_API_KEY (free: https://aistudio.google.com/apikey)"
        )
    except Exception as exc:
        raise _wrap_llm_error(exc) from exc


async def _gemini_complete(system: str, user: str, *, temperature: float) -> str:
    from google import genai
    from google.genai import types

    settings = get_settings()
    client = genai.Client(api_key=settings.gemini_api_key)

    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=user[:12000],
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json",
        ),
    )
    text = response.text or "{}"
    logger.debug("gemini_response", model=settings.gemini_model, chars=len(text))
    return text


async def _openai_complete(system: str, user: str, *, temperature: float) -> str:
    from openai import AsyncOpenAI

    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user[:12000]},
        ],
        response_format={"type": "json_object"},
        temperature=temperature,
    )
    return response.choices[0].message.content or "{}"


def llm_configured() -> bool:
    settings = get_settings()
    return bool(settings.gemini_api_key or settings.openai_api_key)
