import asyncio

import structlog
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from sqlalchemy import select

from core.config import get_settings
from db.models import User, UserSettings
from db.repositories import get_or_create_user
from db.session import async_session_factory
from services.analytics import format_digest, get_skills_report, get_user_stats
from tasks.celery_app import celery_app

logger = structlog.get_logger()


@celery_app.task(name="tasks.digest.send_weekly_digests")
def send_weekly_digests_task() -> dict:
    return asyncio.run(_send_digests())


async def _send_digests() -> dict:
    settings = get_settings()
    if not settings.bot_token:
        return {"sent": 0, "error": "no_bot_token"}

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    sent = 0

    async with async_session_factory() as session:
        result = await session.execute(
            select(User).join(UserSettings).where(UserSettings.digest_enabled.is_(True))
        )
        users = result.scalars().all()

        for user in users:
            try:
                await get_or_create_user(session, user.telegram_id)
                stats = await get_user_stats(session, user.id)
                skills = await get_skills_report(session, user.id)
                text = format_digest(stats, skills)
                await bot.send_message(user.telegram_id, text)
                sent += 1
            except Exception as exc:
                logger.exception("digest_failed", user_id=user.id, error=str(exc))

        await session.commit()

    await bot.session.close()
    return {"sent": sent}
