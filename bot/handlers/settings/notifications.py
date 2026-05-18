from datetime import time

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.notifications_kb import alert_limit_keyboard, notifications_menu, quiet_toggle_keyboard
from bot.states import NotificationSettingsStates
from db.repositories import get_or_create_user

router = Router()


@router.callback_query(F.data == "settings:notifications")
async def open_notifications(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    s = user.settings
    await callback.message.edit_text(
        "<b>🔔 Сповіщення</b>\n\n"
        f"Тихий режим: {'увімк' if s.quiet_enabled else 'вимк'} "
        f"({s.quiet_from or '—'} – {s.quiet_to or '—'})\n"
        f"Ліміт на день: {s.alerts_per_day}\n"
        f"Дайджест: {'увімк' if s.digest_enabled else 'вимк'}",
        reply_markup=notifications_menu(s),
    )
    await callback.answer()


@router.callback_query(F.data == "notif:quiet")
async def notif_quiet(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "🌙 Тихий режим",
        reply_markup=quiet_toggle_keyboard(user.settings.quiet_enabled),
    )
    await callback.answer()


@router.callback_query(F.data == "notif:quiet:on")
async def quiet_on(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.quiet_enabled = True
    await state.set_state(NotificationSettingsStates.edit_quiet_from)
    await callback.message.answer("З якого часу? (формат 23:00)")
    await callback.answer()


@router.callback_query(F.data == "notif:quiet:off")
async def quiet_off(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.quiet_enabled = False
    await callback.answer("✅ Тихий режим вимкнено")


@router.message(NotificationSettingsStates.edit_quiet_from, F.text)
async def save_quiet_from(message: Message, state: FSMContext, session: AsyncSession) -> None:
    t = _parse_time(message.text)
    if not t:
        await message.answer("Формат: HH:MM")
        return
    user = await get_or_create_user(session, message.from_user.id)
    user.settings.quiet_from = t
    await state.set_state(NotificationSettingsStates.edit_quiet_to)
    await message.answer("До якого часу? (формат 08:00)")


@router.message(NotificationSettingsStates.edit_quiet_to, F.text)
async def save_quiet_to(message: Message, state: FSMContext, session: AsyncSession) -> None:
    t = _parse_time(message.text)
    if not t:
        await message.answer("Формат: HH:MM")
        return
    user = await get_or_create_user(session, message.from_user.id)
    user.settings.quiet_to = t
    await state.clear()
    await message.answer("✅ Тихий режим налаштовано")


@router.callback_query(F.data == "notif:limit")
async def notif_limit(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Ліміт алертів на день:",
        reply_markup=alert_limit_keyboard(user.settings.alerts_per_day),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("notif:limit:set:"))
async def set_limit(callback: CallbackQuery, session: AsyncSession) -> None:
    val = int(callback.data.split(":")[-1])
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.alerts_per_day = 999 if val >= 999 else val
    await callback.message.edit_reply_markup(
        reply_markup=alert_limit_keyboard(user.settings.alerts_per_day)
    )
    await callback.answer("✅ Збережено")


@router.callback_query(F.data == "notif:priority_toggle")
async def toggle_priority(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.priority_immediate = not user.settings.priority_immediate
    await callback.message.edit_reply_markup(reply_markup=notifications_menu(user.settings))
    await callback.answer("✅")


@router.callback_query(F.data == "notif:digest")
async def notif_digest(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.digest_enabled = not user.settings.digest_enabled
    await callback.message.edit_reply_markup(reply_markup=notifications_menu(user.settings))
    await callback.answer(
        "Дайджест увімкнено" if user.settings.digest_enabled else "Дайджест вимкнено"
    )


def _parse_time(text: str) -> time | None:
    try:
        parts = text.strip().split(":")
        return time(int(parts[0]), int(parts[1]))
    except (ValueError, IndexError):
        return None
