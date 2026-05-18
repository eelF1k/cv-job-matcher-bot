from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Job, Match, SavedJob
from db.repositories import get_or_create_user
from parsers.registry import SITE_LABELS

router = Router()


@router.message(Command("saved"))
async def cmd_saved(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    result = await session.execute(
        select(Job, Match.score)
        .join(SavedJob, SavedJob.job_id == Job.id)
        .outerjoin(Match, (Match.job_id == Job.id) & (Match.user_id == user.id))
        .where(SavedJob.user_id == user.id)
        .order_by(SavedJob.saved_at.desc())
        .limit(20)
    )
    rows = result.all()

    if not rows:
        await message.answer("📭 Збережених вакансій немає.\nНатисни 💾 на картці алерту.")
        return

    lines = ["<b>💾 Збережені вакансії</b>\n"]
    for job, score in rows:
        site = SITE_LABELS.get(job.site, job.site)
        pct = f" · {score:.0f}%" if score else ""
        lines.append(f'• <a href="{job.url}">{_esc(job.title)}</a>')
        lines.append(f"  <i>{site}{pct}</i>\n")

    await message.answer("\n".join(lines), disable_web_page_preview=True)


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;")
