from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import structlog
from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Job, Match, SavedJob, User
from db.repositories import get_or_create_user
from parsers.registry import SITE_LABELS
from services.job_filters import job_passes_filters
from services.job_enrichment import enrich_job_record, supplement_match_result
from services.match import MatchResult, compute_match
from services.redis_client import get_redis

logger = structlog.get_logger()

SITE_EMOJI = {"djinni": "🟢", "dou": "🔵", "workua": "🟡", "hh": "🟠", "robota": "🟣"}


@dataclass
class AlertBatchResult:
    processed: int
    alerts_sent: int
    top_score: float


async def process_matches_and_alerts(
    session: AsyncSession,
    bot: Bot,
    telegram_id: int,
    *,
    job_limit: int = 25,
) -> AlertBatchResult:
    user = await get_or_create_user(session, telegram_id)
    settings = user.settings
    cv = user.cv

    if user.alerts_paused:
        return AlertBatchResult(processed=0, alerts_sent=0, top_score=0.0)

    result = await session.execute(select(Job).order_by(Job.parsed_at.desc()).limit(job_limit * 3))
    jobs = list(result.scalars().all())

    sent = 0
    processed = 0
    top = 0.0

    for job in jobs:
        parsed_like = _job_as_parsed(job)
        if not job_passes_filters(parsed_like, settings):
            continue

        if await _is_hidden(telegram_id, job.id):
            continue

        processed += 1
        enrich_job_record(job)
        match_result = await compute_match(cv, job)
        match_result = supplement_match_result(cv, job, match_result)
        top = max(top, match_result.score)

        db_match = await _upsert_match(session, user.id, job.id, match_result)

        if match_result.score < settings.min_match:
            continue

        if db_match.notified_at:
            continue

        if not await _can_send_alert(user, match_result.score):
            continue

        await _send_alert(bot, telegram_id, job, match_result, user.id)
        db_match.notified_at = datetime.now(timezone.utc)
        sent += 1

        if sent >= settings.alerts_per_day:
            break

        if processed >= job_limit:
            break

    await session.flush()
    return AlertBatchResult(processed=processed, alerts_sent=sent, top_score=top)


def _job_as_parsed(job: Job):
    from parsers.base import ParsedJob

    return ParsedJob(
        site=job.site,
        url=job.url,
        url_hash=job.url_hash,
        title=job.title,
        company=job.company,
        salary_text=job.salary_text,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        description=job.description,
    )


async def _upsert_match(
    session: AsyncSession,
    user_id: int,
    job_id: int,
    result: MatchResult,
) -> Match:
    stmt = (
        insert(Match)
        .values(
            user_id=user_id,
            job_id=job_id,
            score=result.score,
            matched=result.matched,
            missing=result.missing,
            transferable=result.transferable,
        )
        .on_conflict_do_update(
            constraint="uq_user_job_match",
            set_={
                "score": result.score,
                "matched": result.matched,
                "missing": result.missing,
                "transferable": result.transferable,
            },
        )
        .returning(Match)
    )
    row = await session.execute(stmt)
    match = row.scalar_one()
    return match


async def _can_send_alert(user: User, score: float) -> bool:
    settings = user.settings
    if _in_quiet_hours(settings):
        if settings.priority_immediate and score >= 90:
            return True
        return False

    today_count = await _alerts_sent_today(user.id)
    if today_count >= settings.alerts_per_day:
        return False
    return True


def _in_quiet_hours(settings) -> bool:
    if not settings.quiet_enabled:
        return False
    if not settings.quiet_from or not settings.quiet_to:
        return False

    now = datetime.now().time()
    start, end = settings.quiet_from, settings.quiet_to
    if start <= end:
        return start <= now <= end
    return now >= start or now <= end


async def _alerts_sent_today(user_id: int) -> int:
    # simplified: count via redis per day
    redis = get_redis()
    key = f"alerts_count:{user_id}:{datetime.now(timezone.utc).date().isoformat()}"
    try:
        val = await redis.get(key)
        return int(val or 0)
    except Exception:
        return 0


async def _increment_alert_count(user_id: int) -> None:
    redis = get_redis()
    key = f"alerts_count:{user_id}:{datetime.now(timezone.utc).date().isoformat()}"
    try:
        await redis.incr(key)
        await redis.expire(key, 86400)
    except Exception:
        pass


async def _send_alert(
    bot: Bot,
    telegram_id: int,
    job: Job,
    match: MatchResult,
    user_id: int,
) -> None:
    text = format_alert_message(job, match)
    await bot.send_message(
        telegram_id,
        text,
        reply_markup=alert_keyboard(job),
        disable_web_page_preview=True,
    )
    await _increment_alert_count(user_id)


def format_alert_message(job: Job, match: MatchResult) -> str:
    level = "🟢" if match.score >= 75 else "🟡" if match.score >= 60 else "🟠"
    site = SITE_LABELS.get(job.site, job.site)

    company = job.company or "не вказано"
    if job.site == "djinni" and not job.company:
        company = "приховано на Djinni"

    salary_line = _format_salary_line(job)
    location_line = _format_location_line(job, site)

    matched = ", ".join(match.matched[:8]) or "—"
    missing = ", ".join(match.missing[:6]) or "—"
    trans = "\n".join(f"🔄 {t}" for t in match.transferable[:3])

    lines = [
        f"{level} <b>Match {match.score:.0f}%</b> — {_esc(job.title)}",
        "",
        f"🏢 {company}",
        salary_line,
        location_line,
        "",
        f"✅ Збігів: {matched}",
        f"❌ Бракує: {missing}",
    ]
    if trans:
        lines.append(trans)
    return "\n".join(lines)


def _format_salary_line(job: Job) -> str:
    if job.salary_text:
        return f"💰 {job.salary_text}"
    if job.salary_min or job.salary_max:
        cur = job.currency or ""
        if job.salary_min and job.salary_max:
            return f"💰 {job.salary_min}–{job.salary_max} {cur}".strip()
        if job.salary_min:
            return f"💰 від {job.salary_min} {cur}".strip()
        return f"💰 до {job.salary_max} {cur}".strip()
    return "💰 зарплата не вказана"


def _format_location_line(job: Job, site: str) -> str:
    parts = [f"🌐 {site}"]
    if job.remote is True:
        parts.append("Remote")
    elif job.remote is False:
        parts.append("Офіс/гібрид")
    if job.location:
        parts.append(job.location)
    return " · ".join(parts)


def alert_keyboard(job: Job) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔗 Відкрити вакансію", url=job.url)],
            [
                InlineKeyboardButton(text="💾 Зберегти", callback_data=f"alert:save:{job.id}"),
                InlineKeyboardButton(text="✨ Покращити CV", callback_data=f"alert:improve:{job.id}"),
            ],
            [InlineKeyboardButton(text="🙈 Сховати", callback_data=f"alert:hide:{job.id}")],
        ]
    )


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;")


async def _is_hidden(telegram_id: int, job_id: int) -> bool:
    redis = get_redis()
    try:
        return await redis.sismember(f"hidden:{telegram_id}", str(job_id))
    except Exception:
        return False


async def hide_job(telegram_id: int, job_id: int) -> None:
    redis = get_redis()
    await redis.sadd(f"hidden:{telegram_id}", str(job_id))


async def save_job_for_user(session: AsyncSession, telegram_id: int, job_id: int) -> bool:
    user = await get_or_create_user(session, telegram_id)
    existing = await session.execute(
        select(SavedJob).where(SavedJob.user_id == user.id, SavedJob.job_id == job_id)
    )
    if existing.scalar_one_or_none():
        return False
    session.add(SavedJob(user_id=user.id, job_id=job_id))
    await session.flush()
    return True
