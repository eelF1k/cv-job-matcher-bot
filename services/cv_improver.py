from __future__ import annotations

import json
from dataclasses import dataclass

import structlog
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import CV, CVImproverSettings, CVVersion, Job
from db.repositories import get_or_create_user
from services.ats import ATSResult, compute_ats_score
from services.jd_parser import JobDescription, resolve_job_description
from services.llm import LLMError, LLMRateLimitError, complete_json, llm_configured
from services.match import compute_match
from services.pdf_gen import markdown_to_pdf_bytes

logger = structlog.get_logger()

TONE_HINTS = {
    "aggressive": "Максимально перепиши CV під JD, сміливо підсвічуй релевантний досвід.",
    "moderate": "Підсиль релевантні пункти, зберігай правду та структуру.",
    "light": "Мінімальні правки: додай keywords з JD, не вигадуй досвід.",
}

COVER_STYLE_HINTS = {
    "formal": "Офіційний тон",
    "friendly": "Дружній професійний тон",
    "short": "Коротко, до 200 слів",
}


@dataclass
class GapAnalysis:
    matched: list[str]
    missing: list[str]
    transferable: list[str]


@dataclass
class ImproveResult:
    cv_markdown: str
    cover_letter: str | None
    ats: ATSResult
    gap: GapAnalysis
    match_before: float | None
    match_after: float | None
    version_id: int | None
    job_id: int | None
    degraded: bool = False
    notice: str | None = None


async def improve_cv_for_url(
    session: AsyncSession,
    telegram_id: int,
    url: str,
    *,
    cover_only: bool = False,
    ats_only: bool = False,
) -> ImproveResult:
    user = await get_or_create_user(session, telegram_id)
    if not user.cv or not user.cv.raw_text:
        raise ValueError("Спочатку завантаж CV через /upload")

    settings = user.improver_settings or CVImproverSettings(user_id=user.id)
    jd = await resolve_job_description(session, url)
    cv = user.cv

    job_row = None
    if jd.job_id:
        job_row = await session.get(Job, jd.job_id)

    match_before = None
    if job_row:
        m = await compute_match(cv, job_row)
        match_before = m.score

    gap = await _gap_analysis(cv, jd, settings)

    if ats_only:
        ats = compute_ats_score(cv.raw_text or "", jd)
        return ImproveResult(
            cv_markdown="",
            cover_letter=None,
            ats=ats,
            gap=gap,
            match_before=match_before,
            match_after=None,
            version_id=None,
            job_id=jd.job_id,
        )

    cover_letter = None
    if cover_only:
        cover_letter, _ = await _generate_cover_letter(cv, jd, gap, settings)
        ats = compute_ats_score(cv.raw_text or "", jd)
        return ImproveResult(
            cv_markdown="",
            cover_letter=cover_letter,
            ats=ats,
            gap=gap,
            match_before=match_before,
            match_after=None,
            version_id=None,
            job_id=jd.job_id,
        )

    cv_markdown, llm_cv = await _rewrite_cv(cv, jd, gap, settings)
    ats = compute_ats_score(cv_markdown, jd)
    cover_letter, llm_cover = await _generate_cover_letter(
        cv, jd, gap, settings, improved_cv=cv_markdown
    )
    degraded = not (llm_cv and llm_cover)
    notice = _degraded_notice(llm_cv, llm_cover)

    match_after = None
    if job_row:
        fake_job = Job(
            id=job_row.id,
            site=job_row.site,
            url_hash=job_row.url_hash,
            url=job_row.url,
            title=jd.title,
            company=jd.company,
            description=jd.description,
        )
        m_after = await compute_match(cv, fake_job)
        match_after = m_after.score

    version_id = None
    if settings.save_versions:
        version_id = await _save_version(
            session,
            user.id,
            jd.job_id,
            cv_markdown,
            cover_letter,
            ats.score,
            match_before,
            match_after,
            settings.max_versions,
        )

    return ImproveResult(
        cv_markdown=cv_markdown,
        cover_letter=cover_letter,
        ats=ats,
        gap=gap,
        match_before=match_before,
        match_after=match_after,
        version_id=version_id,
        job_id=jd.job_id,
        degraded=degraded,
        notice=notice,
    )


async def review_cv(session: AsyncSession, telegram_id: int) -> str:
    user = await get_or_create_user(session, telegram_id)
    if not user.cv or not user.cv.raw_text:
        raise ValueError("Спочатку завантаж CV через /upload")
    prompt = (
        'Дай короткий AI review CV (сильні сторони, слабкі, 3 поради). '
        'JSON: {"review": "markdown текст до 400 слів"}'
    )
    if llm_configured():
        data = await complete_json(prompt, user.cv.raw_text[:10000])
        return str(data.get("review") or data.get("text") or json.dumps(data, ensure_ascii=False))
    return "Додай GEMINI_API_KEY в .env для AI review."


async def _gap_analysis(cv: CV, jd: JobDescription, settings: CVImproverSettings) -> GapAnalysis:
    prompt = """Порівняй CV і вакансію. JSON:
{"matched":[],"missing":[],"transferable":[]}"""
    if llm_configured():
        try:
            data = await complete_json(
                prompt,
                f"CV:\n{cv.raw_text[:8000]}\n\nJD:\n{jd.description[:6000]}",
            )
            return GapAnalysis(
                matched=_list(data.get("matched")),
                missing=_list(data.get("missing")),
                transferable=_list(data.get("transferable")),
            )
        except Exception as exc:
            logger.warning("gap_analysis_failed", error=str(exc))

    stack = [s.lower() for s in (cv.primary_stack or [])]
    text = jd.description.lower()
    matched = [s for s in stack if s in text]
    missing = [s for s in stack if s not in text][:6]
    return GapAnalysis(matched=matched, missing=missing, transferable=[])


async def _rewrite_cv(
    cv: CV,
    jd: JobDescription,
    gap: GapAnalysis,
    settings: CVImproverSettings,
) -> tuple[str, bool]:
    lang = _output_lang(settings, jd)
    sections = ", ".join(settings.rewrite_sections or ["summary", "experience"])
    tone = TONE_HINTS.get(settings.tone, TONE_HINTS["moderate"])
    metrics = "Додавай метрики де доречно." if settings.add_metrics else ""

    prompt = f"""Перепиши CV у Markdown під вакансію.
Тон: {tone}
Секції: {sections}
Мова: {lang}
{metrics}
Поверни JSON: {{"cv_markdown": "повний CV у markdown"}}
Не вигадуй компанії чи досвід якого немає в оригіналі."""

    user_msg = (
        f"Оригінал CV:\n{cv.raw_text[:9000]}\n\n"
        f"Вакансія: {jd.title} @ {jd.company or '?'}\n{jd.description[:5000]}\n\n"
        f"Gap matched: {gap.matched}\nmissing: {gap.missing}\ntransferable: {gap.transferable}"
    )

    if llm_configured():
        try:
            data = await complete_json(prompt, user_msg)
            md = data.get("cv_markdown") or data.get("markdown")
            if md:
                return str(md).strip(), True
        except LLMRateLimitError:
            logger.warning("rewrite_cv_rate_limited")
        except (LLMError, Exception) as exc:
            logger.warning("rewrite_cv_failed", error=str(exc))

    return _fallback_cv_markdown(cv, jd, gap), False


async def _generate_cover_letter(
    cv: CV,
    jd: JobDescription,
    gap: GapAnalysis,
    settings: CVImproverSettings,
    improved_cv: str | None = None,
) -> tuple[str, bool]:
    lang = _output_lang(settings, jd)
    style = COVER_STYLE_HINTS.get(settings.cover_style, COVER_STYLE_HINTS["friendly"])
    prompt = f"""Напиши cover letter (3 абзаци: хто ти / чому компанія / приклад досвіду).
Стиль: {style}. Мова: {lang}.
JSON: {{"cover_letter": "текст"}}"""

    cv_part = (improved_cv or cv.raw_text or "")[:6000]
    user_msg = (
        f"Кандидат: {cv.name}, {cv.role}\n"
        f"Вакансія: {jd.title}, {jd.company}\n"
        f"JD: {jd.description[:4000]}\n"
        f"Matched: {gap.matched}, Missing: {gap.missing}"
    )
    if llm_configured():
        try:
            data = await complete_json(prompt, user_msg + f"\n\nCV:\n{cv_part[:3000]}")
            letter = data.get("cover_letter")
            if letter:
                return str(letter).strip(), True
        except LLMRateLimitError:
            logger.warning("cover_letter_rate_limited")
        except (LLMError, Exception) as exc:
            logger.warning("cover_letter_failed", error=str(exc))

    return _fallback_cover_letter(cv, jd, gap), False


def _degraded_notice(llm_cv: bool, llm_cover: bool) -> str | None:
    parts: list[str] = []
    if not llm_cv:
        parts.append("CV без AI-перепису")
    if not llm_cover:
        parts.append("cover letter — шаблон")
    if not parts:
        return None
    return (
        "; ".join(parts)
        + ". Ліміт Gemini або помилка API — спробуй пізніше. "
        "У .env: GEMINI_MODEL=gemini-2.5-flash"
    )


def _fallback_cv_markdown(cv: CV, jd: JobDescription, gap: GapAnalysis) -> str:
    stack = gap.matched or list(cv.primary_stack or [])[:8]
    missing = gap.missing or []
    accent = f"> Додати акцент: {', '.join(missing[:6])}\n" if missing else ""
    company = f" @ {jd.company}" if jd.company else ""
    return (
        f"# {cv.name or 'CV'}\n\n"
        f"> **{jd.title}**{company}\n"
        f"> Релевантні скіли: {', '.join(stack) or '—'}\n"
        f"{accent}\n"
        f"## Summary\n{cv.role or ''}\n\n"
        f"## Skills\n{', '.join(stack)}\n\n"
        f"## Experience\n{(cv.raw_text or '')[:5000]}"
    )


def _fallback_cover_letter(cv: CV, jd: JobDescription, gap: GapAnalysis) -> str:
    from services.fetch_guard import is_blocked_page

    title = jd.title if jd.title and not is_blocked_page(jd.title) else "the open position"
    skills = ", ".join(gap.matched[:5]) if gap.matched else ""
    skills_line = (
        f"My background as {cv.role or 'a developer'} includes {skills}, "
        f"which aligns with your requirements.\n\n"
        if skills
        else f"My background as {cv.role or 'a developer'} aligns with your requirements.\n\n"
    )
    return (
        f"Dear Hiring Manager,\n\n"
        f"I am interested in the {title} position"
        f"{f' at {jd.company}' if jd.company else ''}.\n"
        f"{skills_line}"
        f"Best regards,\n{cv.name or 'Candidate'}"
    )


async def _save_version(
    session: AsyncSession,
    user_id: int,
    job_id: int | None,
    cv_markdown: str,
    cover_letter: str | None,
    ats_score: float,
    match_before: float | None,
    match_after: float | None,
    max_versions: int,
) -> int:
    pdf_bytes = markdown_to_pdf_bytes(cv_markdown)
    version = CVVersion(
        user_id=user_id,
        job_id=job_id,
        cv_markdown=cv_markdown,
        cv_pdf=pdf_bytes,
        cover_letter=cover_letter,
        ats_score=ats_score,
        match_score_before=match_before,
        match_score_after=match_after,
    )
    session.add(version)
    await session.flush()

    count_result = await session.execute(
        select(func.count()).select_from(CVVersion).where(CVVersion.user_id == user_id)
    )
    total = count_result.scalar() or 0
    if total > max_versions:
        old = await session.execute(
            select(CVVersion.id)
            .where(CVVersion.user_id == user_id)
            .order_by(CVVersion.created_at.asc())
            .limit(total - max_versions)
        )
        old_ids = list(old.scalars())
        if old_ids:
            await session.execute(delete(CVVersion).where(CVVersion.id.in_(old_ids)))

    return version.id


def _output_lang(settings: CVImproverSettings, jd: JobDescription) -> str:
    lang = settings.output_lang or "en"
    if lang == "vacancy":
        if any("\u0400" <= c <= "\u04FF" for c in jd.description):
            return "українська"
        return "англійська"
    if lang == "ua":
        return "українська"
    return "англійська"


def _list(value) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(v) for v in value[:15]]
    return [str(value)]


def get_pdf_bytes(cv_markdown: str) -> bytes | None:
    return markdown_to_pdf_bytes(cv_markdown)
