"""Per-user analytics prefs in Redis (no DB migration required)."""

from services.redis_client import get_redis

DEFAULTS = {
    "track_salary": "1",
    "missing_skills": "1",
    "top_skills": "1",
    "report_freq": "weekly",
    "lang": "ua",
}


async def get_pref(telegram_id: int, key: str) -> str:
    redis = get_redis()
    val = await redis.hget(_key(telegram_id), key)
    return val or DEFAULTS.get(key, "")


async def set_pref(telegram_id: int, key: str, value: str) -> None:
    redis = get_redis()
    await redis.hset(_key(telegram_id), key, value)


async def toggle_pref(telegram_id: int, key: str) -> bool:
    current = await get_pref(telegram_id, key)
    new_val = "0" if current == "1" else "1"
    await set_pref(telegram_id, key, new_val)
    return new_val == "1"


async def get_all_prefs(telegram_id: int) -> dict[str, str]:
    redis = get_redis()
    data = await redis.hgetall(_key(telegram_id))
    merged = {**DEFAULTS, **(data or {})}
    return merged


def _key(telegram_id: int) -> str:
    return f"analytics_prefs:{telegram_id}"
