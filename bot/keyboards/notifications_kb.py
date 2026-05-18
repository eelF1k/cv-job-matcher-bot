from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

ALERT_LIMITS = [5, 10, 20, 999]


def notifications_menu(settings) -> InlineKeyboardMarkup:
    quiet = "Увімк ✓" if settings.quiet_enabled else "Вимк"
    digest = "Увімк ✓" if settings.digest_enabled else "Вимк"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"🌙 Тихий режим ({quiet})", callback_data="notif:quiet")],
            [InlineKeyboardButton(text="🔢 Ліміт алертів на день", callback_data="notif:limit")],
            [
                InlineKeyboardButton(
                    text=f"⚡ Пріоритет 90%+: {'так' if settings.priority_immediate else 'ні'}",
                    callback_data="notif:priority_toggle",
                )
            ],
            [InlineKeyboardButton(text=f"📅 Дайджест ({digest})", callback_data="notif:digest")],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:back_main")],
        ]
    )


def alert_limit_keyboard(current: int) -> InlineKeyboardMarkup:
    rows = []
    for val in ALERT_LIMITS:
        label = str(val) if val < 999 else "∞"
        mark = " ✓" if val == current or (val == 999 and current > 20) else ""
        rows.append([
            InlineKeyboardButton(
                text=f"{label}{mark}",
                callback_data=f"notif:limit:set:{val}",
            )
        ])
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:notifications")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def quiet_toggle_keyboard(enabled: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Увімкнути" + (" ✓" if enabled else ""),
                    callback_data="notif:quiet:on",
                ),
                InlineKeyboardButton(
                    text="Вимкнути" + ("" if enabled else " ✓"),
                    callback_data="notif:quiet:off",
                ),
            ],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:notifications")],
        ]
    )
