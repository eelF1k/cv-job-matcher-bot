from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.analytics_kb import analytics_menu, lang_keyboard, report_freq_keyboard
from db.repositories import get_or_create_user
from services.user_prefs import get_all_prefs, get_pref, set_pref, toggle_pref

router = Router()


def _format_analytics_summary(prefs: dict[str, str]) -> str:
    on = lambda k: "✅" if prefs.get(k, "1") == "1" else "❌"
    freq = {"weekly": "Щотижня", "monthly": "Щомісяця", "off": "Вимкнено"}.get(
        prefs.get("report_freq", "weekly"), "Щотижня"
    )
    lang = "UA" if prefs.get("lang") == "ua" else "EN"
    return (
        "<b>📊 Аналітика</b>\n\n"
        f"{on('track_salary')} Зарплатний тренд\n"
        f"{on('missing_skills')} Missing skills\n"
        f"{on('top_skills')} Топ скіли ринку\n"
        f"Звіт missing: {freq}\n"
        f"Мова: {lang}"
    )


@router.callback_query(F.data == "settings:analytics")
async def open_analytics(callback: CallbackQuery, session: AsyncSession) -> None:
    await get_or_create_user(session, callback.from_user.id)
    prefs = await get_all_prefs(callback.from_user.id)
    await callback.message.edit_text(
        _format_analytics_summary(prefs),
        reply_markup=analytics_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "analytics:toggle:salary")
async def toggle_salary(callback: CallbackQuery) -> None:
    await toggle_pref(callback.from_user.id, "track_salary")
    prefs = await get_all_prefs(callback.from_user.id)
    await callback.message.edit_text(
        _format_analytics_summary(prefs), reply_markup=analytics_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "analytics:toggle:missing")
async def toggle_missing(callback: CallbackQuery) -> None:
    await toggle_pref(callback.from_user.id, "missing_skills")
    prefs = await get_all_prefs(callback.from_user.id)
    await callback.message.edit_text(
        _format_analytics_summary(prefs), reply_markup=analytics_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "analytics:toggle:top")
async def toggle_top(callback: CallbackQuery) -> None:
    await toggle_pref(callback.from_user.id, "top_skills")
    prefs = await get_all_prefs(callback.from_user.id)
    await callback.message.edit_text(
        _format_analytics_summary(prefs), reply_markup=analytics_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "analytics:report_freq")
async def report_freq(callback: CallbackQuery) -> None:
    current = await get_pref(callback.from_user.id, "report_freq")
    await callback.message.edit_text(
        "Звіт по missing skills:",
        reply_markup=report_freq_keyboard(current),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("analytics:report:"))
async def set_report_freq(callback: CallbackQuery) -> None:
    freq = callback.data.split(":")[-1]
    await set_pref(callback.from_user.id, "report_freq", freq)
    await callback.answer("✅")


@router.callback_query(F.data == "analytics:lang")
async def analytics_lang(callback: CallbackQuery) -> None:
    current = await get_pref(callback.from_user.id, "lang")
    await callback.message.edit_text("Мова:", reply_markup=lang_keyboard(current))
    await callback.answer()


@router.callback_query(F.data.startswith("analytics:lang:set:"))
async def set_lang(callback: CallbackQuery) -> None:
    lang = callback.data.split(":")[-1]
    await set_pref(callback.from_user.id, "lang", lang)
    await callback.answer("✅")
