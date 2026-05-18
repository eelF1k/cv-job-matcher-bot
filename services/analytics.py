from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import CV, CVVersion, Job, Match, SavedJob
from parsers.registry import SITE_LABELS

SKILL_STOPWORDS = frozenset({
    "and", "or", "the", "for", "with", "from", "your", "our", "you", "will",
    "team", "work", "years", "year", "experience", "required", "plus", "etc",
})


@dataclass
class UserStats:
    jobs_week: int
    jobs_month: int
    jobs_by_site: dict[str, int]
    avg_match: float | None
    matches_count: int
    saved_count: int
    cv_versions: int
    alerts_week: int
    salary_min: int | None
    salary_max: int | None
    salary_median: int | None
    salary_samples: int


@dataclass
class SkillsReport:
    top_market: list[tuple[str, int]]
    user_stack: list[str]
    missing: list[str]
    recommended: list[str]


async def get_user_stats(session: AsyncSession, user_id: int) -> UserStats:
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    jobs_week = await _count_jobs_since(session, week_ago)
    jobs_month = await _count_jobs_since(session, month_ago)
    jobs_by_site = await _jobs_by_site(session, month_ago)

    match_result = await session.execute(
        select(func.avg(Match.score), func.count(Match.id)).where(Match.user_id == user_id)
    )
    avg_match, matches_count = match_result.one()
    avg_match_f = float(avg_match) if avg_match else None

    saved = await session.execute(
        select(func.count()).select_from(SavedJob).where(SavedJob.user_id == user_id)
    )
    versions = await session.execute(
        select(func.count()).select_from(CVVersion).where(CVVersion.user_id == user_id)
    )

    alerts_week = await session.execute(
        select(func.count(Match.id)).where(
            Match.user_id == user_id,
            Match.notified_at.isnot(None),
            Match.notified_at >= week_ago,
        )
    )

    sal_min, sal_max, sal_med, sal_n = await _salary_stats(session, month_ago)

    return UserStats(
        jobs_week=jobs_week,
        jobs_month=jobs_month,
        jobs_by_site=jobs_by_site,
        avg_match=round(avg_match_f, 1) if avg_match_f else None,
        matches_count=matches_count or 0,
        saved_count=saved.scalar() or 0,
        cv_versions=versions.scalar() or 0,
        alerts_week=alerts_week.scalar() or 0,
        salary_min=sal_min,
        salary_max=sal_max,
        salary_median=sal_med,
        salary_samples=sal_n,
    )


async def get_skills_report(session: AsyncSession, user_id: int) -> SkillsReport:
    cv_result = await session.execute(select(CV).where(CV.user_id == user_id))
    cv = cv_result.scalar_one_or_none()
    user_stack = []
    if cv:
        user_stack = list(cv.primary_stack or []) + list(cv.secondary_stack or [])

    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    jobs_result = await session.execute(
        select(Job.title, Job.description).where(Job.parsed_at >= month_ago).limit(500)
    )

    counter: Counter[str] = Counter()
    for title, desc in jobs_result.all():
        for token in _extract_skill_tokens(f"{title} {desc or ''}"):
            counter[token] += 1

    top_market = counter.most_common(15)
    user_lower = {s.lower() for s in user_stack}
    missing = [skill for skill, _ in top_market[:12] if skill not in user_lower][:8]
    recommended = missing[:5]

    return SkillsReport(
        top_market=top_market,
        user_stack=user_stack,
        missing=missing,
        recommended=recommended,
    )


def format_stats_message(stats: UserStats, *, lang: str = "ua") -> str:
    sites_lines = "\n".join(
        f"  • {SITE_LABELS.get(site, site)}: {count}"
        for site, count in sorted(stats.jobs_by_site.items(), key=lambda x: -x[1])[:8]
    ) or "  • —"

    salary_block = "—"
    if stats.salary_samples:
        salary_block = (
            f"{stats.salary_min or '?'} – {stats.salary_max or '?'} "
            f"(медіана {stats.salary_median or '?'}) · n={stats.salary_samples}"
        )

    return (
        "<b>📊 Статистика</b>\n\n"
        f"📥 Вакансій у базі: <b>{stats.jobs_week}</b> за тиждень · <b>{stats.jobs_month}</b> за місяць\n\n"
        f"<b>По сайтах (місяць):</b>\n{sites_lines}\n\n"
        f"🎯 Середній match: <b>{stats.avg_match or '—'}%</b> ({stats.matches_count} оцінок)\n"
        f"📬 Алертів за тиждень: {stats.alerts_week}\n"
        f"💾 Збережено: {stats.saved_count} · Версій CV: {stats.cv_versions}\n\n"
        f"<b>💰 Зарплати (місяць):</b> {salary_block}"
    )


def format_skills_message(report: SkillsReport) -> str:
    top = ", ".join(f"{s} ({c})" for s, c in report.top_market[:10]) or "—"
    stack = ", ".join(report.user_stack[:12]) or "—"
    missing = ", ".join(report.missing) or "—"
    rec = "\n".join(f"  • {r}" for r in report.recommended) or "  • —"

    return (
        "<b>🧠 Скіли ринку (30 днів)</b>\n\n"
        f"<b>Топ у вакансіях:</b>\n{top}\n\n"
        f"<b>Твій стек:</b> {stack}\n\n"
        f"<b>❌ Варто підтягнути:</b> {missing}\n\n"
        f"<b>💡 Пріоритет:</b>\n{rec}"
    )


def format_digest(stats: UserStats, skills: SkillsReport) -> str:
    return (
        "<b>📅 Щотижневий дайджест</b>\n\n"
        + format_stats_message(stats).replace("<b>📊 Статистика</b>\n\n", "")
        + "\n\n"
        + format_skills_message(skills).replace("<b>🧠 Скіли ринку (30 днів)</b>\n\n", "<b>🧠 Скіли:</b>\n")
    )


async def _count_jobs_since(session: AsyncSession, since: datetime) -> int:
    r = await session.execute(select(func.count(Job.id)).where(Job.parsed_at >= since))
    return r.scalar() or 0


async def _jobs_by_site(session: AsyncSession, since: datetime) -> dict[str, int]:
    r = await session.execute(
        select(Job.site, func.count(Job.id))
        .where(Job.parsed_at >= since)
        .group_by(Job.site)
    )
    return {row[0]: row[1] for row in r.all()}


async def _salary_stats(
    session: AsyncSession, since: datetime
) -> tuple[int | None, int | None, int | None, int]:
    r = await session.execute(
        select(Job.salary_min, Job.salary_max).where(
            Job.parsed_at >= since,
            Job.salary_min.isnot(None),
        )
    )
    values: list[int] = []
    for smin, smax in r.all():
        if smin:
            values.append(smin)
        if smax:
            values.append(smax)
    if not values:
        return None, None, None, 0
    values.sort()
    mid = values[len(values) // 2]
    return min(values), max(values), mid, len(values)


def _extract_skill_tokens(text: str) -> list[str]:
    tokens = re.findall(r"[\w+#.]+", text.lower())
    result = []
    for t in tokens:
        if len(t) < 2 or t in SKILL_STOPWORDS:
            continue
        if t.isdigit():
            continue
        result.append(t)
    return result
