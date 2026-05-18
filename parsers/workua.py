from datetime import datetime, timezone
from urllib.parse import urljoin

import structlog
from bs4 import BeautifulSoup

from core.hash_utils import url_hash
from parsers.base import BaseSiteParser, ParsedJob
from parsers.http_client import fetch_text
from services.rate_limiter import acquire_site_slot

logger = structlog.get_logger()

BASE_URL = "https://www.work.ua"


class WorkUaParser(BaseSiteParser):
    site_name = "workua"

    def __init__(self, query: str = "python") -> None:
        self.query = query

    async def fetch_jobs(self) -> list[ParsedJob]:
        if not await acquire_site_slot(self.site_name):
            return []

        url = f"{BASE_URL}/jobs-it/?search={self.query}"
        try:
            html = await fetch_text(url)
        except Exception as exc:
            logger.exception("workua_fetch_failed", error=str(exc))
            return []

        soup = BeautifulSoup(html, "html.parser")
        jobs: list[ParsedJob] = []
        for card in soup.select("div.card-hover, article.job-link, h2 a"):
            link = card if card.name == "a" else card.select_one("a[href*='/jobs/']")
            if not link:
                continue
            href = link.get("href")
            title = link.get_text(strip=True)
            if not href or not title or len(title) < 3:
                continue
            full_url = urljoin(BASE_URL, href)
            jobs.append(
                ParsedJob(
                    site=self.site_name,
                    url=full_url,
                    url_hash=url_hash(full_url),
                    title=title,
                    parsed_at=datetime.now(timezone.utc),
                )
            )

        # dedupe by url in parser output
        seen: set[str] = set()
        unique: list[ParsedJob] = []
        for job in jobs:
            if job.url_hash not in seen:
                seen.add(job.url_hash)
                unique.append(job)

        logger.info("workua_parsed", count=len(unique))
        return unique[:30]
