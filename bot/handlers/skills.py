from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories import get_or_create_user
from services.analytics import format_skills_message, get_skills_report

router = Router()


@router.message(Command("skills"))
async def cmd_skills(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    report = await get_skills_report(session, user.id)
    await message.answer(format_skills_message(report))
