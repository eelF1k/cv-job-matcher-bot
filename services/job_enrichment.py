"""Доповнення полів вакансії з description (RSS часто без компанії/зарплати)."""

import re

from db.models import CV, Job
from parsers.salary import extract_salary_from_text
from services.match import MatchResult


def enrich_job_record(job: Job) -> Job:
    text = f"{job.title}\n{job.description or ''}"

    if not job.salary_text and not job.salary_min:
        sal = extract_salary_from_text(text)
        if sal:
            job.salary_text = sal.salary_text
            job.salary_min = sal.salary_min
            job.salary_max = sal.salary_max
            job.currency = sal.currency or job.currency

    if not job.company:
        job.company = _guess_company(job.title, job.description)

    if job.remote is None:
        low = text.lower()
        if "remote" in low or "віддален" in low:
            job.remote = True
        elif "офіс" in low or "office" in low:
            job.remote = False

    if not job.location:
        job.location = _guess_location(text)

    return job


def supplement_match_result(cv: CV | None, job: Job, result: MatchResult) -> MatchResult:
    """Якщо LLM/heuristic не повернув missing — рахуємо зі стеку CV."""
    if result.missing:
        return result
    if not cv:
        return result
    stack = list(cv.primary_stack or []) + list(cv.secondary_stack or [])
    matched_lower = {m.lower() for m in result.matched}
    missing = [s for s in stack if s.lower() not in matched_lower][:8]
    if not missing:
        return result
    return MatchResult(
        score=result.score,
        matched=result.matched,
        missing=missing,
        transferable=result.transferable,
    )


def _guess_company(title: str, description: str | None) -> str | None:
    for sep in (" — ", " - ", " · ", " | "):
        if sep in title:
            left = title.split(sep, 1)[0].strip()
            if 2 < len(left) < 50 and left.lower() != left.upper():
                return left
    if description:
        m = re.search(
            r"(?:компанія|company|employer)[:\s]+([A-Za-zА-Яа-яІіЇїЄєґҐ0-9][\w\s.&-]{1,40})",
            description,
            re.IGNORECASE,
        )
        if m:
            return m.group(1).strip()
    return None


def _guess_location(text: str) -> str | None:
    m = re.search(
        r"(?:локація|location|місто|city)[:\s]+([A-Za-zА-Яа-яІіЇїЄєґҐ][\w\s,.-]{2,40})",
        text,
        re.IGNORECASE,
    )
    if m:
        return m.group(1).strip()
    if "київ" in text.lower():
        return "Київ"
    if "lviv" in text.lower() or "львів" in text.lower():
        return "Львів"
    return None
