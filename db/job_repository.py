from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Job
from parsers.base import ParsedJob


async def upsert_jobs(session: AsyncSession, jobs: list[ParsedJob]) -> tuple[int, int]:
    """Insert new jobs; return (new_count, total_processed)."""
    if not jobs:
        return 0, 0

    new_count = 0
    for job in jobs:
        stmt = (
            insert(Job)
            .values(
                site=job.site,
                url_hash=job.url_hash,
                url=job.url,
                title=job.title,
                company=job.company,
                salary_text=job.salary_text,
                salary_min=job.salary_min,
                salary_max=job.salary_max,
                currency=job.currency,
                location=job.location,
                remote=job.remote,
                description=job.description,
            )
            .on_conflict_do_nothing(index_elements=["url_hash"])
            .returning(Job.id)
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            new_count += 1

    await session.flush()
    return new_count, len(jobs)


async def count_jobs(session: AsyncSession) -> int:
    result = await session.execute(select(Job.id))
    return len(result.all())
