from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.improver_kb import (
    IMPROVER_MENU,
    cover_styles_keyboard,
    lang_keyboard,
    sections_keyboard,
    tone_keyboard,
    versions_cfg_keyboard,
)
from db.repositories import get_or_create_user

router = Router()


@router.callback_query(F.data == "settings:improver")
async def open_improver(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    s = user.improver_settings
    await callback.message.edit_text(
        "<b>✨ CV Improver</b>\n\n"
        f"Тон: {s.tone}\n"
        f"Секції: {', '.join(s.rewrite_sections or [])}\n"
        f"Cover: {s.cover_style} · Мова: {s.output_lang}\n"
        f"Версії: {'так' if s.save_versions else 'ні'} (max {s.max_versions})",
        reply_markup=IMPROVER_MENU,
    )
    await callback.answer()


@router.callback_query(F.data == "improver:tone")
async def improver_tone(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text("Тон:", reply_markup=tone_keyboard(user.improver_settings.tone))
    await callback.answer()


@router.callback_query(F.data.startswith("improver:tone:set:"))
async def set_tone(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.improver_settings.tone = callback.data.split(":")[-1]
    await callback.message.edit_reply_markup(reply_markup=tone_keyboard(user.improver_settings.tone))
    await callback.answer("✅")


@router.callback_query(F.data == "improver:sections")
async def improver_sections(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Що переписувати:",
        reply_markup=sections_keyboard(list(user.improver_settings.rewrite_sections or [])),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("improver:section:toggle:"))
async def toggle_section(callback: CallbackQuery, session: AsyncSession) -> None:
    sec = callback.data.split(":")[-1]
    user = await get_or_create_user(session, callback.from_user.id)
    sections = list(user.improver_settings.rewrite_sections or [])
    if sec in sections:
        sections.remove(sec)
    else:
        sections.append(sec)
    user.improver_settings.rewrite_sections = sections
    await callback.message.edit_reply_markup(reply_markup=sections_keyboard(sections))
    await callback.answer()


@router.callback_query(F.data == "improver:sections:save")
async def save_sections(callback: CallbackQuery) -> None:
    await callback.answer("✅ Збережено")


@router.callback_query(F.data == "improver:cover_style")
async def improver_cover(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Cover letter:",
        reply_markup=cover_styles_keyboard(user.improver_settings.cover_style),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("improver:cover:set:"))
async def set_cover(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.improver_settings.cover_style = callback.data.split(":")[-1]
    await callback.answer("✅")


@router.callback_query(F.data == "improver:lang")
async def improver_lang(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Мова виводу:",
        reply_markup=lang_keyboard(user.improver_settings.output_lang),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("improver:lang:set:"))
async def set_lang(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.improver_settings.output_lang = callback.data.split(":")[-1]
    await callback.answer("✅")


@router.callback_query(F.data == "improver:versions_cfg")
async def versions_cfg(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Версії CV:",
        reply_markup=versions_cfg_keyboard(user.improver_settings),
    )
    await callback.answer()


@router.callback_query(F.data == "improver:save_toggle")
async def save_toggle(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.improver_settings.save_versions = not user.improver_settings.save_versions
    await callback.message.edit_reply_markup(
        reply_markup=versions_cfg_keyboard(user.improver_settings)
    )
    await callback.answer()


@router.callback_query(F.data == "improver:max_hint")
async def max_hint(callback: CallbackQuery) -> None:
    await callback.answer("Ліміт за замовчуванням: 25 версій", show_alert=True)
