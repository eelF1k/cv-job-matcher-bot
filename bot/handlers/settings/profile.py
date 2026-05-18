from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.settings_kb import (
    CONFIRM_REPARSE,
    LEVEL_BUTTONS,
    PROFILE_MENU,
    SKIP_KEYBOARD,
    STACK_MENU,
)
from bot.states import ProfileSettingsStates
from db.repositories import get_or_create_user, get_user_cv
from services.cv_parser import parse_cv_with_llm

router = Router()


def _format_profile(cv) -> str:
    if not cv:
        return "❌ CV ще не завантажено. Використай /upload"
    langs = ", ".join(f"{l.get('lang', '?')} — {l.get('level', '?')}" for l in (cv.languages_json or []))
    primary = ", ".join(cv.primary_stack or []) or "—"
    secondary = ", ".join(cv.secondary_stack or []) or "—"
    return (
        f"<b>👤 Профіль</b>\n\n"
        f"Ім'я: {cv.name or '—'}\n"
        f"Роль: {cv.role or '—'}\n"
        f"Рівень: {cv.level or '—'} · {cv.years_exp or '?'} років\n"
        f"Мови: {langs or '—'}\n"
        f"Локація: {cv.location or '—'}\n"
        f"Формат: {cv.work_format or '—'} · Релокація: {cv.relocation or '—'}\n"
        f"Primary: {primary}\n"
        f"Secondary: {secondary}"
    )


async def show_profile_menu(callback: CallbackQuery, session: AsyncSession | None = None) -> None:
    if session is None:
        await callback.message.edit_text(
            "⚙️ Профіль — оновіть через /settings",
            reply_markup=PROFILE_MENU,
        )
        await callback.answer()
        return

    user = await get_or_create_user(session, callback.from_user.id)
    text = _format_profile(user.cv)
    await callback.message.edit_text(text, reply_markup=PROFILE_MENU)
    await callback.answer()


@router.callback_query(F.data == "profile:name_role")
async def edit_name_role(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    cv = user.cv
    current = f"{cv.name or '—'} / {cv.role or '—'}" if cv else "— / —"
    await state.set_state(ProfileSettingsStates.edit_name)
    await callback.message.answer(
        f"Поточне: <b>{current}</b>\nВведи нове ім'я:",
        reply_markup=SKIP_KEYBOARD,
    )
    await callback.answer()


@router.message(ProfileSettingsStates.edit_name, F.text)
async def save_name(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    cv = user.cv or await _ensure_cv(session, user.id)
    cv.name = message.text.strip()
    await state.set_state(ProfileSettingsStates.edit_role)
    await message.answer("Введи нову поточну роль:", reply_markup=SKIP_KEYBOARD)


@router.message(ProfileSettingsStates.edit_role, F.text)
async def save_role(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    cv = user.cv
    if cv:
        cv.role = message.text.strip()
    await state.clear()
    await message.answer("✅ Ім'я та роль збережено. /settings")


@router.callback_query(F.data == "profile:skip")
async def skip_field(callback: CallbackQuery, state: FSMContext) -> None:
    current = await state.get_state()
    if current == ProfileSettingsStates.edit_name.state:
        await state.set_state(ProfileSettingsStates.edit_role)
        await callback.message.answer("Введи нову поточну роль або Пропустити:", reply_markup=SKIP_KEYBOARD)
    elif current == ProfileSettingsStates.edit_role.state:
        await state.clear()
        await callback.message.answer("✅ Збережено.")
    await callback.answer()


@router.callback_query(F.data == "profile:level")
async def show_level(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    level = user.cv.level if user.cv else "—"
    await callback.message.edit_text(
        f"Обери рівень (зараз: <b>{level}</b>):",
        reply_markup=LEVEL_BUTTONS,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("profile:level:set:"))
async def set_level(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    level = callback.data.split(":")[-1]
    user = await get_or_create_user(session, callback.from_user.id)
    cv = await _ensure_cv(session, user.id) if not user.cv else user.cv
    cv.level = level
    await state.set_state(ProfileSettingsStates.edit_years)
    years = cv.years_exp or 0
    await callback.message.answer(f"Введи кількість років досвіду (зараз: {years}):")
    await callback.answer("✅ Рівень збережено")


@router.message(ProfileSettingsStates.edit_years, F.text)
async def save_years(message: Message, state: FSMContext, session: AsyncSession) -> None:
    try:
        years = int(message.text.strip())
    except ValueError:
        await message.answer("Введи число, наприклад: 3")
        return
    user = await get_or_create_user(session, message.from_user.id)
    cv = await _ensure_cv(session, user.id) if not user.cv else user.cv
    cv.years_exp = years
    await state.clear()
    await message.answer("✅ Досвід збережено. /settings")


@router.callback_query(F.data == "profile:stack")
async def stack_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text("💻 Технічний стек:", reply_markup=STACK_MENU)
    await callback.answer()


@router.callback_query(F.data == "profile:stack:primary")
async def edit_primary(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    current = ", ".join(user.cv.primary_stack or []) if user.cv else "—"
    await state.set_state(ProfileSettingsStates.edit_primary_stack)
    await callback.message.answer(f"Поточний Primary: {current}\nВведи через кому:")
    await callback.answer()


@router.callback_query(F.data == "profile:stack:secondary")
async def edit_secondary(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    current = ", ".join(user.cv.secondary_stack or []) if user.cv else "—"
    await state.set_state(ProfileSettingsStates.edit_secondary_stack)
    await callback.message.answer(f"Поточний Secondary: {current}\nВведи через кому:")
    await callback.answer()


@router.message(ProfileSettingsStates.edit_primary_stack, F.text)
async def save_primary(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    cv = await _ensure_cv(session, user.id) if not user.cv else user.cv
    cv.primary_stack = [s.strip() for s in message.text.split(",") if s.strip()]
    await state.clear()
    await message.answer("✅ Primary стек збережено.")


@router.message(ProfileSettingsStates.edit_secondary_stack, F.text)
async def save_secondary(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    cv = await _ensure_cv(session, user.id) if not user.cv else user.cv
    cv.secondary_stack = [s.strip() for s in message.text.split(",") if s.strip()]
    await state.clear()
    await message.answer("✅ Secondary стек збережено.")


@router.callback_query(F.data == "profile:reparse")
async def reparse_confirm(callback: CallbackQuery) -> None:
    await callback.message.answer(
        "⚠️ Це перезапише профіль даними з CV. Продовжити?",
        reply_markup=CONFIRM_REPARSE,
    )
    await callback.answer()


@router.callback_query(F.data == "profile:reparse:yes")
async def reparse_cv(callback: CallbackQuery, session: AsyncSession) -> None:
    cv = await get_user_cv(session, (await get_or_create_user(session, callback.from_user.id)).id)
    if not cv or not cv.raw_text:
        await callback.answer("Спочатку завантаж CV через /upload", show_alert=True)
        return
    await callback.message.answer("⏳ Перечитую CV...")
    parsed = await parse_cv_with_llm(cv.raw_text)
    cv.name = parsed.name
    cv.role = parsed.role
    cv.level = parsed.level
    cv.years_exp = parsed.years_exp
    cv.languages_json = parsed.languages
    cv.location = parsed.location
    cv.relocation = parsed.relocation
    cv.work_format = parsed.work_format
    cv.timezone = parsed.timezone
    cv.primary_stack = parsed.primary_stack
    cv.secondary_stack = parsed.secondary_stack
    cv.domains = parsed.domains
    cv.project_types = parsed.project_types
    cv.skills_json = parsed.skills_json
    await callback.message.answer("✅ Профіль оновлено з CV")
    await callback.answer()


@router.callback_query(F.data == "profile:languages")
@router.callback_query(F.data == "profile:location")
async def profile_coming_soon(callback: CallbackQuery) -> None:
    await callback.answer("Цей підрозділ — наступне оновлення", show_alert=True)


async def _ensure_cv(session: AsyncSession, user_id: int):
    from db.models import CV

    cv = CV(user_id=user_id)
    session.add(cv)
    await session.flush()
    return cv
