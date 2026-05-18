import structlog

from parsers.base import BaseSiteParser, ParsedJob

logger = structlog.get_logger()


class LinkedInParser(BaseSiteParser):
    site_name = "linkedin"

    async def fetch_jobs(self) -> list[ParsedJob]:
        logger.info("linkedin_skipped", reason="auth_required")
        return []
