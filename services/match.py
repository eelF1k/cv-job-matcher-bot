from __future__ import annotations

import json
from dataclasses import dataclass

import structlog

from db.models import CV, Job
from services.llm import complete_json, llm_configured
from services.redis_client import get_redis

logger = structlog.get_logger()

MATCH_PROMPT = """Порівняй профіль кандидата з вакансією. Поверни JSON:
{
  "score": число 0-100,
  "matched": ["скіли що є"],
  "missing": ["скіли зі стеку кандидата яких немає у вакансії — мінімум 2 якщо є стек"],
  "transferable": ["релевантний досвід що можна подати"]
}
Оцінюй реалістично для IT-вакансії. Поле missing не залишай порожнім, якщо у кандидата є primary_stack."""

CACHE_TTL = 86400  # 24h


@dataclass
class MatchResult:
    score: float
    matched: list[str]
    missing: list[str]
    transferable: list[str]


async def compute_match(cv: CV | None, job: Job) -> MatchResult:
    cache_key = f"match:v2:{job.url_hash}"
    redis = get_redis()
    try:
        cached = await redis.get(cache_key)
        if cached:
            data = json.loads(cached)
            return MatchResult(
                score=float(data["score"]),
                matched=data.get("matched", []),
                missing=data.get("missing", []),
                transferable=data.get("transferable", []),
            )
    except Exception:
        pass

    if cv and llm_configured():
        result = await _llm_match(cv, job)
    else:
        result = _heuristic_match(cv, job)

    try:
        await redis.setex(cache_key, CACHE_TTL, json.dumps({
            "score": result.score,
            "matched": result.matched,
            "missing": result.missing,
            "transferable": result.transferable,
        }))
    except Exception as exc:
        logger.warning("match_cache_failed", error=str(exc))

    return result


async def _llm_match(cv: CV, job: Job) -> MatchResult:
    profile = {
        "name": cv.name,
        "role": cv.role,
        "level": cv.level,
        "years": cv.years_exp,
        "primary_stack": cv.primary_stack or [],
        "secondary_stack": cv.secondary_stack or [],
        "skills": cv.skills_json or {},
    }
    vacancy = {
        "title": job.title,
        "company": job.company,
        "description": (job.description or "")[:6000],
        "salary": job.salary_text,
    }
    try:
        data = await complete_json(
            MATCH_PROMPT,
            f"Профіль:\n{json.dumps(profile, ensure_ascii=False)}\n\n"
            f"Вакансія:\n{json.dumps(vacancy, ensure_ascii=False)}",
        )
        return MatchResult(
            score=min(100.0, max(0.0, float(data.get("score", 0)))),
            matched=_as_str_list(data.get("matched")),
            missing=_as_str_list(data.get("missing")),
            transferable=_as_str_list(data.get("transferable")),
        )
    except Exception as exc:
        logger.exception("llm_match_failed", error=str(exc))
        return _heuristic_match(cv, job)


def _heuristic_match(cv: CV | None, job: Job) -> MatchResult:
    text = f"{job.title} {job.description or ''}".lower()
    stack: list[str] = []
    if cv:
        stack = list(cv.primary_stack or []) + list(cv.secondary_stack or [])
    matched = [s for s in stack if s.lower() in text]
    missing = [s for s in stack if s.lower() not in text][:6]
    score = 40.0
    if matched:
        score = min(95.0, 45.0 + len(matched) * 12.0)
    if cv and cv.role and cv.role.lower() in job.title.lower():
        score = min(100.0, score + 15.0)
    return MatchResult(
        score=round(score, 1),
        matched=matched,
        missing=missing,
        transferable=[],
    )


def _as_str_list(value) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(v) for v in value[:12]]
    return [str(value)]
