from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories import get_or_create_user

router = Router()


@router.message(Command("pause"))
async def cmd_pause(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    user.alerts_paused = True
    await message.answer("⏸ Алерти призупинено.\n/resume — відновити")


@router.message(Command("resume"))
async def cmd_resume(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    user.alerts_paused = False
    await message.answer("▶️ Алерти знову увімкнено.")
