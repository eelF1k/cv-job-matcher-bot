import structlog

from parsers.base import BaseSiteParser, ParsedJob

logger = structlog.get_logger()


class RobotaUaParser(BaseSiteParser):
    """Playwright parser — week 2 stub (enable with playwright extra)."""

    site_name = "robota"

    async def fetch_jobs(self) -> list[ParsedJob]:
        logger.info("robota_skipped", reason="playwright_not_configured")
        return []
