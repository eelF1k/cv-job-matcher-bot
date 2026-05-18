from celery import Celery
from celery.schedules import crontab

from core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "cv_job_matcher",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["tasks.scrape", "tasks.match", "tasks.digest"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Kyiv",
    enable_utc=True,
    beat_schedule={
        "scrape-all-users-6h": {
            "task": "tasks.scrape.scrape_all_users_task",
            "schedule": crontab(minute=0, hour="*/6"),
        },
        "weekly-digest": {
            "task": "tasks.digest.send_weekly_digests",
            "schedule": crontab(hour=10, minute=0, day_of_week=0),
        },
    },
)
