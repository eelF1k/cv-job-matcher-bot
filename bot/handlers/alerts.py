from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Job
from services.alerts import hide_job, save_job_for_user

router = Router()


@router.callback_query(F.data.startswith("alert:save:"))
async def alert_save(callback: CallbackQuery, session: AsyncSession) -> None:
    job_id = int(callback.data.split(":")[-1])
    added = await save_job_for_user(session, callback.from_user.id, job_id)
    await callback.answer("💾 Збережено" if added else "Вже в збережених")
    await callback.message.edit_reply_markup(reply_markup=None)


@router.callback_query(F.data.startswith("alert:hide:"))
async def alert_hide(callback: CallbackQuery) -> None:
    job_id = int(callback.data.split(":")[-1])
    await hide_job(callback.from_user.id, job_id)
    await callback.answer("🙈 Сховано")
    try:
        await callback.message.delete()
    except Exception:
        pass


@router.callback_query(F.data.startswith("alert:improve:"))
async def alert_improve(callback: CallbackQuery, session: AsyncSession) -> None:
    from bot.handlers.improve import _run_improve

    job_id = int(callback.data.split(":")[-1])
    result = await session.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        await callback.answer("Вакансію не знайдено", show_alert=True)
        return
    await callback.answer("✨ Генерую CV…")
    await _run_improve(callback.message, session, job.url, full=True)
