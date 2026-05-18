from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from parsers.registry import ALL_SITES, SITE_LABELS

SCHEDULE_OPTIONS = [
    ("every_1h", "Щогодини"),
    ("every_3h", "Кожні 3 год"),
    ("every_6h", "Кожні 6 год"),
    ("daily", "Раз на добу"),
    ("manual", "Тільки вручну"),
]

MATCH_OPTIONS = [40, 50, 60, 65, 70, 80, 90]

EXP_OPTIONS = ["1+", "2+", "3+", "5+"]
EMPLOY_OPTIONS = [
    ("full-time", "Full-time"),
    ("part-time", "Part-time"),
    ("contract", "Contract"),
]
LANG_OPTIONS = [("any", "Будь-яка"), ("ua", "UA"), ("en", "EN")]
DEPTH_OPTIONS = [("new", "Нові"), ("week", "Тиждень"), ("month", "Місяць")]
CURRENCY_OPTIONS = ["USD", "EUR", "UAH"]


def search_main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🌐 Сайти для парсингу", callback_data="search:sites")],
            [InlineKeyboardButton(text="🎯 Цільові ролі", callback_data="search:roles")],
            [InlineKeyboardButton(text="📊 Мінімальний % збігу", callback_data="search:min_match")],
            [InlineKeyboardButton(text="💰 Зарплатна вилка", callback_data="search:salary")],
            [InlineKeyboardButton(text="🔧 Додаткові фільтри", callback_data="search:filters")],
            [InlineKeyboardButton(text="⏰ Розклад парсингу", callback_data="search:schedule")],
            [InlineKeyboardButton(text="🚫 Blacklist", callback_data="search:blacklist")],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:back_main")],
        ]
    )


def sites_keyboard(enabled: list[str]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for site in ALL_SITES[:6]:  # main sites in 2 columns
        mark = "✅" if site in enabled else "◻️"
        label = SITE_LABELS.get(site, site)
        row.append(
            InlineKeyboardButton(
                text=f"{mark} {label}",
                callback_data=f"search:site:toggle:{site}",
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="💾 Зберегти", callback_data="search:sites:save")])
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:search")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def min_match_keyboard(current: int) -> InlineKeyboardMarkup:
    row = []
    rows = []
    for val in MATCH_OPTIONS:
        mark = " ✓" if val == current else ""
        row.append(
            InlineKeyboardButton(
                text=f"{val}%{mark}",
                callback_data=f"search:min_match:set:{val}",
            )
        )
        if len(row) == 4:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:search")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def schedule_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = []
    for key, label in SCHEDULE_OPTIONS:
        mark = " ✓" if key == current else ""
        rows.append(
            [InlineKeyboardButton(text=f"{label}{mark}", callback_data=f"search:schedule:set:{key}")]
        )
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:search")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def filters_keyboard(settings) -> InlineKeyboardMarkup:
    exp = settings.min_experience or "2+"
    emp = settings.employment_type or "full-time"
    lang = settings.lang_filter or "any"
    salary_only = "Так" if settings.only_with_salary else "Ні"
    depth = settings.parse_depth or "new"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=f"Досвід: {exp}", callback_data="search:filters:exp"),
            ],
            [
                InlineKeyboardButton(
                    text=f"Зайнятість: {emp}", callback_data="search:filters:employment"
                ),
            ],
            [
                InlineKeyboardButton(text=f"Мова: {lang}", callback_data="search:filters:lang"),
            ],
            [
                InlineKeyboardButton(
                    text=f"З зарплатою: {salary_only}",
                    callback_data="search:filters:salary_toggle",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=f"Глибина: {depth}", callback_data="search:filters:depth"
                ),
            ],
            [InlineKeyboardButton(text="✏️ Стоп-слова", callback_data="search:stop_words")],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:search")],
        ]
    )


def salary_menu(settings) -> InlineKeyboardMarkup:
    cur = settings.currency or "USD"
    smin = settings.salary_min or "—"
    smax = settings.salary_max or "—"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"Мін: {smin}", callback_data="search:salary:min"
                ),
                InlineKeyboardButton(
                    text=f"Макс: {smax}", callback_data="search:salary:max"
                ),
            ],
            [InlineKeyboardButton(text=f"Валюта: {cur}", callback_data="search:salary:currency")],
            [InlineKeyboardButton(text="🗑️ Очистити", callback_data="search:salary:clear")],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:search")],
        ]
    )


def currency_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{c}{' ✓' if c == current else ''}",
                callback_data=f"search:currency:set:{c}",
            )
        ]
        for c in CURRENCY_OPTIONS
    ]
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="search:salary")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def blacklist_keyboard(companies: list[str]) -> InlineKeyboardMarkup:
    rows = []
    for idx, company in enumerate(companies[:8]):
        rows.append(
            [
                InlineKeyboardButton(text=company[:30], callback_data="search:noop"),
                InlineKeyboardButton(text="❌", callback_data=f"search:blacklist:rm:{idx}"),
            ]
        )
    rows.append([InlineKeyboardButton(text="+ Додати компанію", callback_data="search:blacklist:add")])
    rows.append([InlineKeyboardButton(text="🗑️ Очистити все", callback_data="search:blacklist:clear")])
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:search")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
