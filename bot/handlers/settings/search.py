from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.search_kb import (
    blacklist_keyboard,
    currency_keyboard,
    filters_keyboard,
    min_match_keyboard,
    salary_menu,
    schedule_keyboard,
    search_main_menu,
    sites_keyboard,
)
from bot.keyboards.settings_kb import SETTINGS_MAIN
from bot.states import SearchSettingsStates
from db.repositories import get_or_create_user

router = Router()


def _format_search_summary(settings) -> str:
    sites = ", ".join(settings.sites or []) or "—"
    roles = ", ".join(settings.roles or []) or "—"
    sal = "—"
    if settings.salary_min or settings.salary_max:
        sal = f"{settings.salary_min or '?'}–{settings.salary_max or '?'} {settings.currency}"
    return (
        "<b>🔍 Пошук вакансій</b>\n\n"
        f"Сайти: {sites}\n"
        f"Ролі: {roles}\n"
        f"Мін. match: {settings.min_match}%\n"
        f"Зарплата: {sal}\n"
        f"Розклад: {settings.schedule}\n"
        f"Стоп-слова: {', '.join(settings.stop_words or []) or '—'}\n"
        f"Blacklist: {len(settings.blacklist or [])} компаній"
    )


async def show_search_menu(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        _format_search_summary(user.settings),
        reply_markup=search_main_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "settings:search")
async def open_search(callback: CallbackQuery, session: AsyncSession) -> None:
    await show_search_menu(callback, session)


@router.callback_query(F.data == "settings:back_main")
async def back_to_main(callback: CallbackQuery) -> None:
    await callback.message.edit_text("⚙️ <b>Налаштування</b>\nОбери блок:", reply_markup=SETTINGS_MAIN)
    await callback.answer()


@router.callback_query(F.data == "search:sites")
async def search_sites(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Обери сайти (тап — увімк/вимк):",
        reply_markup=sites_keyboard(user.settings.sites or []),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("search:site:toggle:"))
async def toggle_site(callback: CallbackQuery, session: AsyncSession) -> None:
    site = callback.data.split(":")[-1]
    user = await get_or_create_user(session, callback.from_user.id)
    sites = list(user.settings.sites or [])
    if site in sites:
        sites.remove(site)
    else:
        sites.append(site)
    user.settings.sites = sites
    await callback.message.edit_reply_markup(reply_markup=sites_keyboard(sites))
    await callback.answer()


@router.callback_query(F.data == "search:sites:save")
async def save_sites(callback: CallbackQuery) -> None:
    await callback.answer("✅ Сайти збережено")


@router.callback_query(F.data == "search:min_match")
async def search_min_match(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Мінімальний % збігу:",
        reply_markup=min_match_keyboard(user.settings.min_match),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("search:min_match:set:"))
async def set_min_match(callback: CallbackQuery, session: AsyncSession) -> None:
    value = int(callback.data.split(":")[-1])
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.min_match = value
    await callback.message.edit_reply_markup(reply_markup=min_match_keyboard(value))
    await callback.answer("✅ Збережено")


@router.callback_query(F.data == "search:schedule")
async def search_schedule(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Розклад автопарсингу:",
        reply_markup=schedule_keyboard(user.settings.schedule),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("search:schedule:set:"))
async def set_schedule(callback: CallbackQuery, session: AsyncSession) -> None:
    value = callback.data.split(":")[-1]
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.schedule = value
    await callback.message.edit_reply_markup(reply_markup=schedule_keyboard(value))
    await callback.answer("✅ Збережено")


@router.callback_query(F.data == "search:roles")
async def edit_roles(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    current = ", ".join(user.settings.roles or [])
    await state.set_state(SearchSettingsStates.edit_roles)
    await callback.message.answer(
        f"Поточні ролі: {current or '—'}\nВведи через кому (наприклад: Python Developer, AI Developer):"
    )
    await callback.answer()


@router.message(SearchSettingsStates.edit_roles, F.text)
async def save_roles(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    user.settings.roles = [r.strip() for r in message.text.split(",") if r.strip()]
    await state.clear()
    await message.answer("✅ Ролі збережено. /settings")


@router.callback_query(F.data == "search:stop_words")
async def edit_stop_words(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    current = ", ".join(user.settings.stop_words or [])
    await state.set_state(SearchSettingsStates.edit_stop_words)
    await callback.message.answer(f"Поточні стоп-слова: {current}\nВведи через кому:")
    await callback.answer()


@router.message(SearchSettingsStates.edit_stop_words, F.text)
async def save_stop_words(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    user.settings.stop_words = [w.strip() for w in message.text.split(",") if w.strip()]
    await state.clear()
    await message.answer("✅ Стоп-слова збережено.")


@router.callback_query(F.data == "search:salary")
async def search_salary(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    s = user.settings
    text = f"Зарплатна вилка ({s.currency}): {s.salary_min or '—'} — {s.salary_max or '—'}"
    await callback.message.edit_text(text, reply_markup=salary_menu(s))
    await callback.answer()


@router.callback_query(F.data == "search:salary:min")
async def salary_min_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SearchSettingsStates.edit_salary_min)
    await callback.message.answer("Введи мінімальну зарплату (0 — вимкнути):")
    await callback.answer()


@router.callback_query(F.data == "search:salary:max")
async def salary_max_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SearchSettingsStates.edit_salary_max)
    await callback.message.answer("Введи максимальну зарплату (0 — вимкнути):")
    await callback.answer()


@router.message(SearchSettingsStates.edit_salary_min, F.text)
async def save_salary_min(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    try:
        val = int(message.text.strip())
        user.settings.salary_min = None if val == 0 else val
    except ValueError:
        await message.answer("Введи число")
        return
    await state.clear()
    await message.answer("✅ Мінімум збережено.")


@router.message(SearchSettingsStates.edit_salary_max, F.text)
async def save_salary_max(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    try:
        val = int(message.text.strip())
        user.settings.salary_max = None if val == 0 else val
    except ValueError:
        await message.answer("Введи число")
        return
    await state.clear()
    await message.answer("✅ Максимум збережено.")


@router.callback_query(F.data == "search:salary:currency")
async def salary_currency(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Валюта:",
        reply_markup=currency_keyboard(user.settings.currency),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("search:currency:set:"))
async def set_currency(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.currency = callback.data.split(":")[-1]
    await callback.answer("✅ Валюта збережена")


@router.callback_query(F.data == "search:salary:clear")
async def clear_salary(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.salary_min = None
    user.settings.salary_max = None
    await callback.answer("✅ Вилку очищено")


@router.callback_query(F.data == "search:filters")
async def search_filters(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    await callback.message.edit_text(
        "Додаткові фільтри:",
        reply_markup=filters_keyboard(user.settings),
    )
    await callback.answer()


@router.callback_query(F.data == "search:filters:salary_toggle")
async def toggle_salary_only(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.only_with_salary = not user.settings.only_with_salary
    await callback.message.edit_reply_markup(reply_markup=filters_keyboard(user.settings))
    await callback.answer()


@router.callback_query(F.data == "search:filters:exp")
async def cycle_exp(callback: CallbackQuery, session: AsyncSession) -> None:
    opts = ["1+", "2+", "3+", "5+"]
    user = await get_or_create_user(session, callback.from_user.id)
    cur = user.settings.min_experience or "2+"
    user.settings.min_experience = opts[(opts.index(cur) + 1) % len(opts)] if cur in opts else "2+"
    await callback.message.edit_reply_markup(reply_markup=filters_keyboard(user.settings))
    await callback.answer()


@router.callback_query(F.data == "search:filters:employment")
async def cycle_employment(callback: CallbackQuery, session: AsyncSession) -> None:
    opts = ["full-time", "part-time", "contract"]
    user = await get_or_create_user(session, callback.from_user.id)
    cur = user.settings.employment_type or "full-time"
    user.settings.employment_type = opts[(opts.index(cur) + 1) % len(opts)] if cur in opts else "full-time"
    await callback.message.edit_reply_markup(reply_markup=filters_keyboard(user.settings))
    await callback.answer()


@router.callback_query(F.data == "search:filters:lang")
async def cycle_lang(callback: CallbackQuery, session: AsyncSession) -> None:
    opts = ["any", "ua", "en"]
    user = await get_or_create_user(session, callback.from_user.id)
    cur = user.settings.lang_filter or "any"
    user.settings.lang_filter = opts[(opts.index(cur) + 1) % len(opts)]
    await callback.message.edit_reply_markup(reply_markup=filters_keyboard(user.settings))
    await callback.answer()


@router.callback_query(F.data == "search:filters:depth")
async def cycle_depth(callback: CallbackQuery, session: AsyncSession) -> None:
    opts = ["new", "week", "month"]
    user = await get_or_create_user(session, callback.from_user.id)
    cur = user.settings.parse_depth or "new"
    user.settings.parse_depth = opts[(opts.index(cur) + 1) % len(opts)]
    await callback.message.edit_reply_markup(reply_markup=filters_keyboard(user.settings))
    await callback.answer()


@router.callback_query(F.data == "search:blacklist")
async def search_blacklist(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    companies = user.settings.blacklist or []
    text = "Blacklist порожній" if not companies else "Компанії в blacklist:"
    await callback.message.edit_text(text, reply_markup=blacklist_keyboard(companies))
    await callback.answer()


@router.callback_query(F.data == "search:blacklist:add")
async def blacklist_add(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SearchSettingsStates.add_blacklist_company)
    await callback.message.answer("Введи назву компанії:")
    await callback.answer()


@router.message(SearchSettingsStates.add_blacklist_company, F.text)
async def save_blacklist(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    bl = list(user.settings.blacklist or [])
    name = message.text.strip()
    if name and name not in bl:
        bl.append(name)
    user.settings.blacklist = bl
    await state.clear()
    await message.answer(f"✅ Додано: {name}")


@router.callback_query(F.data == "search:blacklist:clear")
async def blacklist_clear(callback: CallbackQuery, session: AsyncSession) -> None:
    user = await get_or_create_user(session, callback.from_user.id)
    user.settings.blacklist = []
    await callback.message.edit_reply_markup(reply_markup=blacklist_keyboard([]))
    await callback.answer("✅ Очищено")


@router.callback_query(F.data.startswith("search:blacklist:rm:"))
async def blacklist_remove(callback: CallbackQuery, session: AsyncSession) -> None:
    idx = int(callback.data.split(":")[-1])
    user = await get_or_create_user(session, callback.from_user.id)
    bl = list(user.settings.blacklist or [])
    if 0 <= idx < len(bl):
        bl.pop(idx)
    user.settings.blacklist = bl
    await callback.message.edit_reply_markup(reply_markup=blacklist_keyboard(bl))
    await callback.answer()


@router.callback_query(F.data == "search:noop")
async def noop(callback: CallbackQuery) -> None:
    await callback.answer()
