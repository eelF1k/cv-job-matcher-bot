import asyncio

import structlog

from tasks.celery_app import celery_app

logger = structlog.get_logger()


@celery_app.task(name="tasks.match.match_user_task")
def match_user_task(telegram_id: int) -> dict:
    """Compute matches and send alerts (without bot — alerts skipped in worker)."""
    async def _inner() -> dict:
        from db.session import async_session_factory
        from services.match import compute_match
        from db.models import Job
        from db.repositories import get_or_create_user
        from sqlalchemy import select

        async with async_session_factory() as session:
            user = await get_or_create_user(session, telegram_id)
            jobs = await session.execute(select(Job).order_by(Job.parsed_at.desc()).limit(30))
            count = 0
            for job in jobs.scalars():
                await compute_match(user.cv, job)
                count += 1
            await session.commit()
            return {"matched_jobs": count}

    return asyncio.run(_inner())
