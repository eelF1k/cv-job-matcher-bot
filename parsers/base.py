from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ParsedJob:
    site: str
    url: str
    url_hash: str
    title: str
    company: str | None = None
    salary_text: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    currency: str | None = None
    location: str | None = None
    remote: bool | None = None
    description: str | None = None
    parsed_at: datetime | None = None


class BaseSiteParser(ABC):
    site_name: str

    @abstractmethod
    async def fetch_jobs(self) -> list[ParsedJob]:
        """Fetch and parse jobs from the site."""
