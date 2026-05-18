from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def confirm_keyboard(yes_data: str, no_data: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Так", callback_data=yes_data),
                InlineKeyboardButton(text="❌ Ні", callback_data=no_data),
            ]
        ]
    )
