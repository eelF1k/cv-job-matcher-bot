import asyncio

import structlog

from db.session import async_session_factory
from services.scraper import run_scan_all_users, run_scan_for_user
from tasks.celery_app import celery_app

logger = structlog.get_logger()


def _run_async(coro):
    return asyncio.run(coro)


@celery_app.task(name="tasks.scrape.scrape_user_task")
def scrape_user_task(telegram_id: int) -> dict:
    async def _inner() -> dict:
        async with async_session_factory() as session:
            result = await run_scan_for_user(session, telegram_id)
            await session.commit()
            return {
                "fetched": result.fetched,
                "new_saved": result.new_saved,
                "matched_filters": result.matched_filters,
                "sites": result.sites_scanned,
            }

    try:
        return _run_async(_inner())
    except Exception as exc:
        logger.exception("scrape_user_task_failed", telegram_id=telegram_id, error=str(exc))
        raise


@celery_app.task(name="tasks.scrape.scrape_all_users_task")
def scrape_all_users_task() -> dict:
    async def _inner() -> dict:
        async with async_session_factory() as session:
            count = await run_scan_all_users(session)
            await session.commit()
            return {"users_scanned": count}

    try:
        return _run_async(_inner())
    except Exception as exc:
        logger.exception("scrape_all_users_task_failed", error=str(exc))
        raise
