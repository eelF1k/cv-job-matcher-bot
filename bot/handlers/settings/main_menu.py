from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.settings_kb import SETTINGS_MAIN
from db.repositories import get_or_create_user

router = Router()


@router.message(Command("settings"))
async def cmd_settings(message: Message, session: AsyncSession) -> None:
    await get_or_create_user(session, message.from_user.id)
    await message.answer("⚙️ <b>Налаштування</b>\nОбери блок:", reply_markup=SETTINGS_MAIN)


@router.callback_query(F.data == "settings:back")
@router.callback_query(F.data == "settings:close")
async def settings_close(callback: CallbackQuery) -> None:
    await callback.message.delete()
    await callback.answer()


@router.callback_query(F.data == "settings:profile")
async def open_profile(callback: CallbackQuery, session: AsyncSession) -> None:
    from bot.handlers.settings.profile import show_profile_menu

    await show_profile_menu(callback, session)


@router.callback_query(
    F.data.in_(
        {
            "settings:account",
        }
    )
)
async def settings_stub(callback: CallbackQuery) -> None:
    stubs = {
        "settings:account": "🔐 Акаунт — скоро",
    }
    await callback.answer(stubs.get(callback.data, ""), show_alert=True)
