from __future__ import annotations

from dataclasses import dataclass

import structlog
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.hash_utils import url_hash
from db.models import Job
from parsers.http_client import fetch_text
from services.fetch_guard import blocked_site_message, is_blocked_page
from services.llm import complete_json, llm_configured

logger = structlog.get_logger()

JD_EXTRACT_PROMPT = """Витягни з тексту вакансії JSON:
{
  "title": "назва",
  "company": "компанія або null",
  "required_skills": [],
  "nice_to_have": [],
  "keywords": [],
  "summary": "короткий опис вимог"
}
"""


@dataclass
class JobDescription:
    title: str
    company: str | None
    description: str
    url: str
    job_id: int | None = None
    required_skills: list[str] | None = None
    nice_to_have: list[str] | None = None
    keywords: list[str] | None = None


def normalize_job_url(url: str) -> str:
    return url.strip().split("#")[0].rstrip("/")


def _db_job_to_jd(job: Job) -> JobDescription:
    return JobDescription(
        title=job.title,
        company=job.company,
        description=job.description or job.title,
        url=job.url,
        job_id=job.id,
    )


def _valid_db_description(job: Job) -> bool:
    desc = (job.description or "").strip()
    if len(desc) < 80:
        return False
    return not is_blocked_page(desc)


async def resolve_job_description(session: AsyncSession, url: str) -> JobDescription:
    url = normalize_job_url(url)
    h = url_hash(url)
    result = await session.execute(select(Job).where(Job.url_hash == h))
    job = result.scalar_one_or_none()

    if job and _valid_db_description(job):
        return _db_job_to_jd(job)

    fetched = await _fetch_page_text(url)
    if fetched and not is_blocked_page(fetched):
        parsed = await _parse_jd_text(fetched, url)
        if job:
            parsed.job_id = job.id
            if not parsed.title or parsed.title == "Vacancy":
                parsed.title = job.title
            if not parsed.company:
                parsed.company = job.company
        return parsed

    if job and job.title and not is_blocked_page(job.title):
        if _valid_db_description(job):
            return _db_job_to_jd(job)
        raise ValueError(
            blocked_site_message(url)
            + "\n\nУ БД є лише назва вакансії — повний опис не завантажився."
        )

    if fetched and is_blocked_page(fetched):
        raise ValueError(blocked_site_message(url))

    if not fetched:
        raise ValueError("Не вдалося завантажити сторінку вакансії (мережа або 404).")

    raise ValueError(blocked_site_message(url))


async def _fetch_page_text(url: str) -> str:
    try:
        html = await fetch_text(url)
    except Exception as exc:
        logger.exception("jd_fetch_failed", url=url, error=str(exc))
        return ""
    return _html_to_job_text(html, url)


def _html_to_job_text(html: str, url: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    if "djinni.co" in url:
        title_el = soup.find("h1")
        body_el = soup.select_one(".job-post__description")
        if body_el:
            title = title_el.get_text(strip=True) if title_el else ""
            body = body_el.get_text(separator="\n", strip=True)
            return f"{title}\n\n{body}"[:15000]

    if "jobs.dou.ua" in url or "dou.ua/vacancies" in url:
        title_el = soup.find("h1")
        body_el = soup.select_one(".b-typo.vacancy-section") or soup.select_one(".vacancy")
        if body_el:
            title = title_el.get_text(strip=True) if title_el else ""
            return f"{title}\n\n{body_el.get_text(separator='\n', strip=True)}"[:15000]

    text = soup.get_text(separator="\n", strip=True)
    return text[:15000]


async def _parse_jd_text(text: str, url: str) -> JobDescription:
    if is_blocked_page(text):
        raise ValueError(blocked_site_message(url))

    if llm_configured():
        try:
            data = await complete_json(JD_EXTRACT_PROMPT, text[:12000])
            return JobDescription(
                title=data.get("title") or "Vacancy",
                company=data.get("company"),
                description=text[:8000],
                url=url,
                required_skills=data.get("required_skills", []),
                nice_to_have=data.get("nice_to_have", []),
                keywords=data.get("keywords", []),
            )
        except Exception as exc:
            logger.warning("jd_llm_parse_failed", error=str(exc))

    title_line = text.split("\n", 1)[0].strip()[:200]
    if is_blocked_page(title_line):
        raise ValueError(blocked_site_message(url))
    return JobDescription(
        title=title_line or "Vacancy",
        company=None,
        description=text[:8000],
        url=url,
    )
