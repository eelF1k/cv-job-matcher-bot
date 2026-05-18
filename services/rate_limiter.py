import structlog

from services.redis_client import get_redis

logger = structlog.get_logger()


async def acquire_site_slot(site: str, *, limit: int = 12, window_sec: int = 60) -> bool:
    """Redis sliding window rate limit per parser site."""
    try:
        redis = get_redis()
        key = f"rate:{site}"
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window_sec)
        if count > limit:
            logger.warning("rate_limit_hit", site=site, count=count)
            return False
        return True
    except Exception as exc:
        logger.warning("rate_limiter_unavailable", site=site, error=str(exc))
        return True
