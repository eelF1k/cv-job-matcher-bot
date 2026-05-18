from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Job
from parsers.registry import SITE_LABELS

router = Router()

SITE_EMOJI = {
    "djinni": "🟢",
    "dou": "🔵",
    "workua": "🟡",
    "hh": "🟠",
    "robota": "🟣",
}


@router.message(Command("history"))
async def cmd_history(message: Message, session: AsyncSession) -> None:
    await _send_jobs_list(message, session, page=0)


@router.message(Command("jobs"))
async def cmd_jobs(message: Message, session: AsyncSession) -> None:
    await _send_jobs_list(message, session, page=0)


@router.callback_query(F.data.startswith("history:page:"))
async def history_page(callback: CallbackQuery, session: AsyncSession) -> None:
    page = int(callback.data.split(":")[-1])
    await _send_jobs_list(callback.message, session, page=page, edit=True)
    await callback.answer()


async def _send_jobs_list(
    message: Message,
    session: AsyncSession,
    *,
    page: int,
    edit: bool = False,
) -> None:
    per_page = 10
    offset = page * per_page

    total_result = await session.execute(select(Job.id))
    total = len(total_result.all())

    result = await session.execute(
        select(Job).order_by(Job.parsed_at.desc()).offset(offset).limit(per_page)
    )
    jobs = list(result.scalars().all())

    if not jobs:
        text = "📭 Вакансій у базі ще немає.\nЗапусти /scan"
        if edit:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    lines = [f"<b>📋 Вакансії</b> ({offset + 1}–{offset + len(jobs)} з {total})\n"]
    for job in jobs:
        emoji = SITE_EMOJI.get(job.site, "⚪")
        site = SITE_LABELS.get(job.site, job.site)
        company = f" · {job.company}" if job.company else ""
        lines.append(f'{emoji} <a href="{job.url}">{_esc(job.title)}</a>')
        lines.append(f"   <i>{site}{company}</i>\n")

    text = "\n".join(lines)
    nav = _pagination_kb(page, total, per_page)

    if edit:
        await message.edit_text(text, reply_markup=nav, disable_web_page_preview=True)
    else:
        await message.answer(text, reply_markup=nav, disable_web_page_preview=True)


def _pagination_kb(page: int, total: int, per_page: int) -> InlineKeyboardMarkup | None:
    buttons = []
    if page > 0:
        buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"history:page:{page - 1}"))
    if (page + 1) * per_page < total:
        buttons.append(InlineKeyboardButton(text="Далі ▶️", callback_data=f"history:page:{page + 1}"))
    if not buttons:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;")
