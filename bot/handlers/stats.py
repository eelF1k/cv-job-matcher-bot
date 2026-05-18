from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories import get_or_create_user
from services.analytics import format_stats_message, get_user_stats

router = Router()


@router.message(Command("stats"))
async def cmd_stats(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    stats = await get_user_stats(session, user.id)
    await message.answer(format_stats_message(stats))
