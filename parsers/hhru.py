from datetime import datetime, timezone

import structlog

from core.hash_utils import url_hash
from parsers.base import BaseSiteParser, ParsedJob
from parsers.http_client import fetch_json
from services.rate_limiter import acquire_site_slot

logger = structlog.get_logger()

API_URL = "https://api.hh.ru/vacancies"


class HhUaParser(BaseSiteParser):
    site_name = "hh"

    def __init__(self, query: str = "python developer", area: int = 5) -> None:
        self.query = query
        self.area = area  # 5 = Ukraine in HH API

    async def fetch_jobs(self) -> list[ParsedJob]:
        if not await acquire_site_slot(self.site_name):
            return []

        try:
            data = await fetch_json(
                API_URL,
                params={
                    "text": self.query,
                    "area": self.area,
                    "per_page": 30,
                    "order_by": "publication_time",
                },
            )
        except Exception as exc:
            logger.exception("hh_fetch_failed", error=str(exc))
            return []

        jobs: list[ParsedJob] = []
        for item in data.get("items", []):
            url = item.get("alternate_url") or f"https://hh.ru/vacancy/{item.get('id')}"
            employer = item.get("employer") or {}
            salary = item.get("salary")
            salary_text = None
            salary_min = salary_max = None
            currency = None
            if salary:
                salary_min = salary.get("from")
                salary_max = salary.get("to")
                currency = salary.get("currency")
                parts = [str(salary_min or ""), str(salary_max or "")]
                salary_text = "–".join(p for p in parts if p) + (f" {currency}" if currency else "")

            snippet = item.get("snippet") or {}
            description = " ".join(
                filter(None, [snippet.get("requirement"), snippet.get("responsibility")])
            )

            jobs.append(
                ParsedJob(
                    site=self.site_name,
                    url=url,
                    url_hash=url_hash(url),
                    title=item.get("name", "Vacancy"),
                    company=employer.get("name"),
                    salary_text=salary_text,
                    salary_min=salary_min,
                    salary_max=salary_max,
                    currency=currency,
                    description=description[:5000] if description else None,
                    remote=item.get("schedule", {}).get("id") == "remote",
                    parsed_at=datetime.now(timezone.utc),
                )
            )
        logger.info("hh_parsed", count=len(jobs))
        return jobs
