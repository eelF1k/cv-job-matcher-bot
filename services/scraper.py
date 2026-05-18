from dataclasses import dataclass

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.job_repository import upsert_jobs
from db.models import Job, User, UserSettings
from db.repositories import get_or_create_user
from parsers.base import ParsedJob
from parsers.registry import SITE_LABELS, build_parser
from services.job_filters import analyze_filter_rejections, format_rejection_hints, job_passes_filters

logger = structlog.get_logger()


@dataclass
class ScanResult:
    sites_scanned: list[str]
    fetched: int
    new_saved: int
    matched_filters: int
    sample_titles: list[str]
    filter_rejections: dict[str, int]


def _search_query(settings: UserSettings) -> str:
    roles = settings.roles or ["python"]
    return roles[0].split()[0].lower() if roles else "python"


async def run_scan_for_user(session: AsyncSession, telegram_id: int) -> ScanResult:
    user = await get_or_create_user(session, telegram_id)
    settings = user.settings
    if not settings:
        raise ValueError("User settings not found")

    query = _search_query(settings)
    sites = settings.sites or ["djinni", "dou"]
    all_parsed: list[ParsedJob] = []
    sites_scanned: list[str] = []

    for site in sites:
        parser = build_parser(site, query=query)
        if not parser:
            logger.warning("parser_missing", site=site)
            continue
        label = SITE_LABELS.get(parser.site_name, site)
        sites_scanned.append(label)
        try:
            jobs = await parser.fetch_jobs()
            all_parsed.extend(jobs)
        except Exception as exc:
            logger.exception("parser_failed", site=site, error=str(exc))

    # Усі вакансії в БД; фільтри — для алертів / match (тиждень 3)
    new_saved, _ = await upsert_jobs(session, all_parsed)
    filtered = [j for j in all_parsed if job_passes_filters(j, settings)]
    rejections = analyze_filter_rejections(all_parsed, settings)

    if filtered:
        sample = [j.title for j in filtered[:5]]
    else:
        sample = [j.title for j in all_parsed[:3]]

    logger.info(
        "scan_complete",
        telegram_id=telegram_id,
        fetched=len(all_parsed),
        filtered=len(filtered),
        new=new_saved,
        rejections=rejections,
    )
    return ScanResult(
        sites_scanned=sites_scanned,
        fetched=len(all_parsed),
        new_saved=new_saved,
        matched_filters=len(filtered),
        sample_titles=sample,
        filter_rejections=rejections,
    )


async def run_scan_all_users(session: AsyncSession) -> int:
    """Scan for users whose schedule is not manual-only."""
    result = await session.execute(
        select(User).join(UserSettings).where(UserSettings.schedule != "manual")
    )
    users = result.scalars().all()
    count = 0
    for user in users:
        try:
            await run_scan_for_user(session, user.telegram_id)
            count += 1
        except Exception as exc:
            logger.exception("scheduled_scan_failed", user_id=user.id, error=str(exc))
    return count


async def get_recent_jobs(session: AsyncSession, limit: int = 10) -> list[Job]:
    result = await session.execute(select(Job).order_by(Job.parsed_at.desc()).limit(limit))
    return list(result.scalars().all())
