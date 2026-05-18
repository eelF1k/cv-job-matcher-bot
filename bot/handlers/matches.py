from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Job, Match
from db.repositories import get_or_create_user
from parsers.registry import SITE_LABELS

router = Router()


@router.message(Command("matches"))
async def cmd_matches(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    min_score = user.settings.min_match if user.settings else 65

    result = await session.execute(
        select(Job, Match)
        .join(Match, Match.job_id == Job.id)
        .where(Match.user_id == user.id, Match.score >= min_score)
        .order_by(Match.score.desc())
        .limit(15)
    )
    rows = result.all()

    if not rows:
        await message.answer(
            f"📭 Немає вакансій з match ≥ {min_score}%.\n"
            "Завантаж CV (/upload) і запусти /scan"
        )
        return

    lines = [f"<b>🎯 Топ match (≥{min_score}%)</b>\n"]
    for job, match in rows:
        site = SITE_LABELS.get(job.site, job.site)
        lines.append(f'• <b>{match.score:.0f}%</b> <a href="{job.url}">{_esc(job.title)}</a>')
        lines.append(f"  <i>{site}</i>\n")

    await message.answer("\n".join(lines), disable_web_page_preview=True)


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;")
