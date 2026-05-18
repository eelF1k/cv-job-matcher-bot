from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.confirm_kb import confirm_keyboard
from bot.states import AccountStates
from db.models import CV, CVVersion, Match, SavedJob, User
from db.repositories import get_or_create_user
from services.redis_client import get_redis

router = Router()


@router.message(Command("clear"))
async def cmd_clear(message: Message, state: FSMContext) -> None:
    await state.set_state(AccountStates.confirm_delete)
    await message.answer(
        "⚠️ Це видалить CV, налаштування, match-и та збережені вакансії.\n"
        "Напиши <b>ВИДАЛИТИ</b> для підтвердження або /start щоб скасувати.",
        reply_markup=confirm_keyboard("clear:yes", "clear:no"),
    )


@router.callback_query(F.data == "clear:no")
async def clear_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("Скасовано.")
    await callback.answer()


@router.callback_query(F.data == "clear:yes")
async def clear_confirm_btn(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AccountStates.confirm_delete)
    await callback.message.answer("Напиши слово: ВИДАЛИТИ")
    await callback.answer()


@router.message(AccountStates.confirm_delete, F.text)
async def clear_execute(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if message.text.strip().upper() != "ВИДАЛИТИ":
        await message.answer("Скасовано. Очікувався текст ВИДАЛИТИ")
        await state.clear()
        return

    user = await get_or_create_user(session, message.from_user.id)
    uid = user.id
    tg = message.from_user.id

    await session.execute(delete(Match).where(Match.user_id == uid))
    await session.execute(delete(SavedJob).where(SavedJob.user_id == uid))
    await session.execute(delete(CVVersion).where(CVVersion.user_id == uid))
    await session.execute(delete(CV).where(CV.user_id == uid))

    try:
        redis = get_redis()
        await redis.delete(f"analytics_prefs:{tg}")
        await redis.delete(f"hidden:{tg}")
    except Exception:
        pass

    await state.clear()
    await message.answer("🗑 Усі твої дані видалено. /upload — завантажити CV знову.")
