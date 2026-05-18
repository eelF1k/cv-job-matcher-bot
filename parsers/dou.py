from datetime import datetime, timezone
from urllib.parse import urljoin

import structlog
from bs4 import BeautifulSoup

from core.hash_utils import url_hash
from parsers.base import BaseSiteParser, ParsedJob
from parsers.http_client import fetch_text
from services.rate_limiter import acquire_site_slot

logger = structlog.get_logger()

BASE_URL = "https://jobs.dou.ua"


class DouParser(BaseSiteParser):
    site_name = "dou"

    def __init__(self, search: str = "python") -> None:
        self.search = search

    async def fetch_jobs(self) -> list[ParsedJob]:
        if not await acquire_site_slot(self.site_name):
            return []

        url = f"{BASE_URL}/vacancies/?search={self.search}"
        try:
            html = await fetch_text(url)
        except Exception as exc:
            logger.exception("dou_fetch_failed", error=str(exc))
            return []

        soup = BeautifulSoup(html, "html.parser")
        jobs: list[ParsedJob] = []
        for link in soup.select("a.vt"):
            href = link.get("href")
            title = link.get_text(strip=True)
            if not href or not title:
                continue
            full_url = urljoin(BASE_URL, href)
            company_el = link.find_previous("a", class_="company")
            company = company_el.get_text(strip=True) if company_el else None
            jobs.append(
                ParsedJob(
                    site=self.site_name,
                    url=full_url,
                    url_hash=url_hash(full_url),
                    title=title,
                    company=company,
                    parsed_at=datetime.now(timezone.utc),
                )
            )
        logger.info("dou_parsed", count=len(jobs))
        return jobs[:40]
