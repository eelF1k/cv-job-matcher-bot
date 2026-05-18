from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

IMPROVER_MENU = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="🎨 Тон переписування", callback_data="improver:tone")],
        [InlineKeyboardButton(text="📝 Що переписувати", callback_data="improver:sections")],
        [InlineKeyboardButton(text="📄 Cover letter стиль", callback_data="improver:cover_style")],
        [InlineKeyboardButton(text="🌍 Мова виводу", callback_data="improver:lang")],
        [InlineKeyboardButton(text="📁 Версії CV", callback_data="improver:versions_cfg")],
        [InlineKeyboardButton(text="← Назад", callback_data="settings:back_main")],
    ]
)

TONES = ["aggressive", "moderate", "light"]
COVER_STYLES = ["formal", "friendly", "short"]
LANGS = [("en", "EN"), ("ua", "UA"), ("vacancy", "Як у вакансії")]
SECTIONS = ["summary", "experience", "skills", "projects"]


def tone_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{t.capitalize()}{' ✓' if t == current else ''}",
                callback_data=f"improver:tone:set:{t}",
            )
        ]
        for t in TONES
    ]
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:improver")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def sections_keyboard(selected: list[str]) -> InlineKeyboardMarkup:
    rows = []
    for sec in SECTIONS:
        mark = "✅" if sec in selected else "◻️"
        rows.append([
            InlineKeyboardButton(
                text=f"{mark} {sec.capitalize()}",
                callback_data=f"improver:section:toggle:{sec}",
            )
        ])
    rows.append([InlineKeyboardButton(text="💾 Зберегти", callback_data="improver:sections:save")])
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:improver")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cover_styles_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{s}{' ✓' if s == current else ''}",
                callback_data=f"improver:cover:set:{s}",
            )
        ]
        for s in COVER_STYLES
    ]
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:improver")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def lang_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"{label}{' ✓' if code == current else ''}",
                callback_data=f"improver:lang:set:{code}",
            )
        ]
        for code, label in LANGS
    ]
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="settings:improver")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def versions_cfg_keyboard(settings) -> InlineKeyboardMarkup:
    save = "Так ✓" if settings.save_versions else "Ні"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"Зберігати: {save}", callback_data="improver:save_toggle")],
            [InlineKeyboardButton(text=f"Ліміт: {settings.max_versions}", callback_data="improver:max_hint")],
            [InlineKeyboardButton(text="← Назад", callback_data="settings:improver")],
        ]
    )
