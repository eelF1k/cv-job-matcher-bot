import asyncio
import sys

import structlog
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.handlers import router as main_router
from bot.middlewares import DbSessionMiddleware
from core.config import get_settings
from core.logging import setup_logging
from db.session import init_db

logger = structlog.get_logger()


async def main() -> None:
    setup_logging()
    settings = get_settings()

    if not settings.bot_token:
        logger.error("BOT_TOKEN is not set. Copy .env.example to .env")
        sys.exit(1)

    await init_db()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.middleware(DbSessionMiddleware())
    dp.include_router(main_router)

    logger.info("bot_starting", mode=settings.bot_mode)
    if settings.bot_mode == "webhook" and settings.webhook_url:
        # Webhook setup — week 2
        await dp.start_polling(bot)
    else:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
