from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def analytics_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📈 Зарплатний тренд",
                    callback_data="analytics:toggle:salary",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🧠 Missing skills",
                    callback_data="analytics:toggle:missing",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏆 Топ скіли ринку",
                    callback_data="analytics:toggle:top",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📅 Звіт missing skills",
                    callback_data="analytics:report_freq",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🇺🇦/🇬🇧 Мова аналітики",
                    callback_data="analytics:lang",
                )
            ],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:back_main")],
        ]
    )


def report_freq_keyboard(current: str) -> InlineKeyboardMarkup:
    opts = [("weekly", "Щотижня"), ("monthly", "Щомісяця"), ("off", "Вимкнено")]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"{label}{' ✓' if key == current else ''}",
                    callback_data=f"analytics:report:{key}",
                )
            ]
            for key, label in opts
        ]
        + [[InlineKeyboardButton(text="← Назад", callback_data="settings:analytics")]]
    )


def lang_keyboard(current: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"🇺🇦 UA{' ✓' if current == 'ua' else ''}",
                    callback_data="analytics:lang:set:ua",
                ),
                InlineKeyboardButton(
                    text=f"🇬🇧 EN{' ✓' if current == 'en' else ''}",
                    callback_data="analytics:lang:set:en",
                ),
            ],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:analytics")],
        ]
    )
