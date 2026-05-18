from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

SETTINGS_MAIN = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="👤 Профіль та CV", callback_data="settings:profile")],
        [InlineKeyboardButton(text="🔍 Пошук вакансій", callback_data="settings:search")],
        [InlineKeyboardButton(text="✨ CV Improver", callback_data="settings:improver")],
        [InlineKeyboardButton(text="🔔 Сповіщення", callback_data="settings:notifications")],
        [InlineKeyboardButton(text="📊 Аналітика", callback_data="settings:analytics")],
        [InlineKeyboardButton(text="🔐 Акаунт та приватність", callback_data="settings:account")],
        [InlineKeyboardButton(text="❌ Закрити", callback_data="settings:close")],
    ]
)

PROFILE_MENU = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Ім'я та роль", callback_data="profile:name_role")],
        [InlineKeyboardButton(text="📊 Рівень та досвід", callback_data="profile:level")],
        [InlineKeyboardButton(text="🌍 Мови спілкування", callback_data="profile:languages")],
        [InlineKeyboardButton(text="📍 Локація та формат", callback_data="profile:location")],
        [InlineKeyboardButton(text="💻 Технічний стек", callback_data="profile:stack")],
        [InlineKeyboardButton(text="🔄 Перечитати з CV", callback_data="profile:reparse")],
        [InlineKeyboardButton(text="← Назад", callback_data="settings:back")],
    ]
)

LEVEL_BUTTONS = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="Junior", callback_data="profile:level:set:junior"),
            InlineKeyboardButton(text="Middle", callback_data="profile:level:set:middle"),
        ],
        [
            InlineKeyboardButton(text="Senior", callback_data="profile:level:set:senior"),
            InlineKeyboardButton(text="Lead", callback_data="profile:level:set:lead"),
        ],
        [InlineKeyboardButton(text="← Назад", callback_data="settings:profile")],
    ]
)

STACK_MENU = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Primary стек", callback_data="profile:stack:primary")],
        [InlineKeyboardButton(text="✏️ Secondary стек", callback_data="profile:stack:secondary")],
        [InlineKeyboardButton(text="← Назад", callback_data="settings:profile")],
    ]
)

SKIP_KEYBOARD = InlineKeyboardMarkup(
    inline_keyboard=[[InlineKeyboardButton(text="⏭ Пропустити", callback_data="profile:skip")]]
)

CONFIRM_REPARSE = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Так, перечитати", callback_data="profile:reparse:yes"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data="settings:profile"),
        ]
    ]
)
