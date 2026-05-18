from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories import get_or_create_user
from services.alerts import process_matches_and_alerts
from services.job_filters import format_rejection_hints
from services.scraper import run_scan_for_user

router = Router()


@router.message(Command("scan"))
async def cmd_scan(message: Message, session: AsyncSession) -> None:
    await get_or_create_user(session, message.from_user.id)
    status = await message.answer("🔍 Сканую вакансії… Це може зайняти 1–2 хв.")

    try:
        result = await run_scan_for_user(session, message.from_user.id)
    except Exception:
        await status.edit_text("❌ Помилка сканування. Перевір Redis/інтернет і спробуй ще раз.")
        return

    await status.edit_text(
        f"✅ Знайдено {result.fetched} вакансій.\n🧠 Рахую match % (Gemini)…"
    )
    try:
        alert_result = await process_matches_and_alerts(
            session, message.bot, message.from_user.id
        )
    except Exception:
        alert_result = None

    sites = ", ".join(result.sites_scanned) or "—"
    samples = "\n".join(f"• {t}" for t in result.sample_titles) if result.sample_titles else "—"

    hints = ""
    if result.matched_filters == 0 and result.filter_rejections:
        hints = (
            "\n\n<b>Чому відфільтровано:</b>\n"
            f"{format_rejection_hints(result.filter_rejections)}\n\n"
            "<i>/settings → Пошук → Додаткові фільтри</i>"
        )
    elif result.matched_filters == 0:
        hints = "\n\n<i>Перевір ролі та фільтри в /settings → Пошук</i>"

    label = "Підходять (приклади)" if result.matched_filters else "Знайдено (не під фільтри)"

    match_line = ""
    if alert_result:
        match_line = (
            f"🧠 Match оброблено: {alert_result.processed}\n"
            f"📬 Алертів надіслано: {alert_result.alerts_sent}\n"
            f"🏆 Найвищий score: {alert_result.top_score:.0f}%\n\n"
        )

    await status.edit_text(
        f"✅ <b>Сканування завершено</b>\n\n"
        f"🌐 Сайти: {sites}\n"
        f"📥 Знайдено: {result.fetched}\n"
        f"🆕 Нових у базі: {result.new_saved}\n"
        f"🎯 Підходять під фільтри: {result.matched_filters}\n\n"
        f"{match_line}"
        f"<b>{label}:</b>\n{samples}{hints}\n\n"
        f"<i>/matches — топ за match · /saved — збережені</i>"
    )
