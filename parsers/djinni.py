import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import structlog

from core.hash_utils import url_hash
from parsers.base import BaseSiteParser, ParsedJob
from parsers.http_client import fetch_text
from parsers.salary import extract_salary_from_text
from services.rate_limiter import acquire_site_slot

logger = structlog.get_logger()


class DjinniParser(BaseSiteParser):
    site_name = "djinni"

    def __init__(self, keywords: str = "python") -> None:
        self.keywords = keywords

    async def fetch_jobs(self) -> list[ParsedJob]:
        if not await acquire_site_slot(self.site_name):
            return []

        rss_url = f"https://djinni.co/jobs/rss/?keywords={self.keywords}"
        try:
            xml_text = await fetch_text(rss_url)
        except Exception as exc:
            logger.exception("djinni_fetch_failed", error=str(exc))
            return []

        jobs: list[ParsedJob] = []
        root = ET.fromstring(xml_text)
        for item in root.findall(".//item"):
            title_el = item.find("title")
            link_el = item.find("link")
            desc_el = item.find("description")
            if link_el is None or link_el.text is None:
                continue
            title = (title_el.text if title_el is not None else "Vacancy").strip()
            url = link_el.text.strip()
            company = _extract_company(title)
            description = _clean_html(desc_el.text if desc_el is not None else "")
            role_title = _extract_role(title)
            full_text = f"{title}\n{description}"
            sal = extract_salary_from_text(full_text)
            jobs.append(
                ParsedJob(
                    site=self.site_name,
                    url=url,
                    url_hash=url_hash(url),
                    title=role_title,
                    company=company,
                    salary_text=sal.salary_text if sal else None,
                    salary_min=sal.salary_min if sal else None,
                    salary_max=sal.salary_max if sal else None,
                    currency=sal.currency if sal else None,
                    description=description[:5000] if description else None,
                    remote="remote" in full_text.lower() or "віддален" in full_text.lower(),
                    parsed_at=datetime.now(timezone.utc),
                )
            )
        logger.info("djinni_parsed", count=len(jobs))
        return jobs


def _extract_company(title: str) -> str | None:
    for sep in (" — ", " - ", " · ", " | "):
        if sep in title:
            left = title.split(sep, 1)[0].strip()
            if 2 < len(left) < 50:
                return left
    return None


def _extract_role(title: str) -> str:
    if " — " in title:
        return title.split(" — ", 1)[-1].strip()
    if " - " in title:
        return title.split(" - ", 1)[-1].strip()
    return title


def _clean_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text).strip()
