import re
from html import escape

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import BufferedInputFile, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import CVVersion, Job
from db.repositories import get_or_create_user
import structlog

from services.cv_improver import improve_cv_for_url, review_cv
from services.llm import LLMError, LLMRateLimitError

logger = structlog.get_logger()
from services.pdf_gen import markdown_to_pdf_bytes

router = Router()

URL_RE = re.compile(r"https?://\S+")


@router.message(Command("improve"))
async def cmd_improve(message: Message, command: CommandObject, session: AsyncSession) -> None:
    url = _extract_url(command.args, message.text)
    if not url:
        await message.answer("Надішли: /improve https://djinni.co/jobs/...")
        return
    await _run_improve(message, session, url, full=True)


@router.message(Command("cover"))
async def cmd_cover(message: Message, command: CommandObject, session: AsyncSession) -> None:
    url = _extract_url(command.args, message.text)
    if not url:
        await message.answer("Надішли: /cover https://...")
        return
    await _run_improve(message, session, url, cover_only=True)


@router.message(Command("ats"))
async def cmd_ats(message: Message, command: CommandObject, session: AsyncSession) -> None:
    url = _extract_url(command.args, message.text)
    if not url:
        await message.answer("Надішли: /ats https://...")
        return
    status = await message.answer("⏳ Рахую ATS score…")
    try:
        result = await improve_cv_for_url(
            session, message.from_user.id, url, ats_only=True
        )
    except ValueError as e:
        await status.edit_text(f"❌ {e}")
        return
    except Exception:
        await status.edit_text("❌ Помилка. Перевір URL або спробуй пізніше.")
        return

    found = ", ".join(result.ats.found_keywords[:10]) or "—"
    missing = ", ".join(result.ats.missing_keywords[:8]) or "—"
    await status.edit_text(
        f"<b>ATS Score: {result.ats.score}%</b>\n\n"
        f"✅ Keywords: {found}\n"
        f"❌ Бракує: {missing}"
    )


@router.message(Command("review"))
async def cmd_review(message: Message, session: AsyncSession) -> None:
    status = await message.answer("⏳ AI review CV…")
    try:
        text = await review_cv(session, message.from_user.id)
    except ValueError as e:
        await status.edit_text(f"❌ {e}")
        return
    await status.edit_text(text[:4000])


@router.message(Command("versions"))
async def cmd_versions(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message.from_user.id)
    result = await session.execute(
        select(CVVersion, Job.title, Job.company)
        .outerjoin(Job, Job.id == CVVersion.job_id)
        .where(CVVersion.user_id == user.id)
        .order_by(CVVersion.created_at.desc())
        .limit(15)
    )
    rows = result.all()
    if not rows:
        await message.answer("📭 Версій ще немає.\n/improve [URL] — створити першу.")
        return

    lines = ["<b>📁 Версії CV</b>\n"]
    for ver, title, company in rows:
        job_label = title or "—"
        if company:
            job_label += f" @ {company}"
        lines.append(
            f"• #{ver.id} — {job_label}\n"
            f"  ATS {ver.ats_score or '?'}% · match {ver.match_score_before or '?'}→{ver.match_score_after or '?'}\n"
            f"  /version_{ver.id}"
        )
    await message.answer("\n".join(lines))


@router.message(Command(commands=["version"]))
async def cmd_version_detail(message: Message, session: AsyncSession) -> None:
    await message.answer("Використай /versions або надішли номер версії після перегляду списку.")


@router.message(lambda m: m.text and m.text.startswith("/version_"))
async def send_version(message: Message, session: AsyncSession) -> None:
    try:
        vid = int(message.text.split("_", 1)[1])
    except ValueError:
        return
    user = await get_or_create_user(session, message.from_user.id)
    ver = await session.get(CVVersion, vid)
    if not ver or ver.user_id != user.id:
        await message.answer("Версію не знайдено")
        return
    await _deliver_result(message, ver.cv_markdown or "", ver.cover_letter, ver.ats_score)


async def _run_improve(
    message: Message,
    session: AsyncSession,
    url: str,
    *,
    full: bool = False,
    cover_only: bool = False,
) -> None:
    status = await message.answer("✨ Покращую CV… (1–2 хв, Gemini)")

    try:
        result = await improve_cv_for_url(
            session,
            message.from_user.id,
            url,
            cover_only=cover_only,
        )
    except ValueError as e:
        await status.edit_text(f"❌ {e}")
        return
    except LLMRateLimitError as e:
        wait = e.retry_after_seconds or 60
        await status.edit_text(
            f"⏳ Ліміт Gemini API. Спробуй через ~{wait} с.\n"
            "У .env встанови GEMINI_MODEL=gemini-2.5-flash і перезапусти бота."
        )
        return
    except LLMError as e:
        await status.edit_text(f"❌ AI: {e}")
        return
    except Exception as exc:
        logger.exception("improve_failed", error=str(exc))
        hint = _error_hint(exc)
        await status.edit_text(f"❌ Не вдалося обробити.\n{hint}")
        return

    summary = _format_summary(result, cover_only)
    try:
        await status.edit_text(summary)
    except Exception as exc:
        logger.warning("improve_summary_edit_failed", error=str(exc))
        await status.edit_text("✅ Готово! Файли надсилаю нижче…")

    if result.cv_markdown:
        await _deliver_result(
            message, result.cv_markdown, result.cover_letter, result.ats.score
        )
    elif result.cover_letter:
        await message.answer(
            f"<b>Cover letter</b>\n\n{escape(result.cover_letter[:3500])}"
        )


def _format_summary(result, cover_only: bool) -> str:
    lines = ["✅ <b>Готово!</b>\n"]
    if not cover_only:
        lines.append(f"🎯 ATS: <b>{result.ats.score}%</b>")
    if result.match_before is not None:
        lines.append(f"📊 Match: {result.match_before:.0f}% → {result.match_after or result.match_before:.0f}%")
    lines.append(f"✅ Gap: {escape(', '.join(result.gap.matched[:6]) or '—')}")
    lines.append(f"❌ Missing: {escape(', '.join(result.gap.missing[:5]) or '—')}")
    if result.version_id:
        lines.append(f"\n💾 Збережено версію #{result.version_id}")
    if result.notice:
        lines.append(f"\n⚠️ {escape(result.notice)}")
    return "\n".join(lines)


def _error_hint(exc: Exception) -> str:
    msg = str(exc).lower()
    if "libgobject" in msg or "weasyprint" in msg:
        return "PDF на Windows без GTK — це вже виправлено, перезапусти бота."
    if "429" in msg or "quota" in msg or "resource_exhausted" in msg:
        return "Ліміт Gemini API — зачекай ~1 хв."
    if "gemini" in msg or "api key" in msg:
        return "Перевір GEMINI_API_KEY і GEMINI_MODEL=gemini-2.5-flash у .env."
    if "connection" in msg and "redis" in msg:
        return "Redis недоступний — запусти redis або docker compose up redis."
    return "Перевір URL, CV (/upload) і логи бота."


async def _deliver_result(
    message: Message,
    cv_md: str,
    cover: str | None,
    ats_score: float | None,
) -> None:
    fname = f"cv_improved_{ats_score or 0:.0f}.md"
    await message.answer_document(
        BufferedInputFile(cv_md.encode("utf-8"), filename=fname),
    )
    pdf = markdown_to_pdf_bytes(cv_md)
    if pdf:
        await message.answer_document(
            BufferedInputFile(pdf, filename=fname.replace(".md", ".pdf")),
        )
    if cover:
        await message.answer(
            f"<b>Cover letter</b>\n\n{escape(cover[:3500])}",
            reply_markup=None,
        )


def _extract_url(args: str | None, text: str | None) -> str | None:
    if args and args.startswith("http"):
        return args.strip().split()[0]
    if text:
        m = URL_RE.search(text)
        if m:
            return m.group(0).rstrip(")")
    return None
