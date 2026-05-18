from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import health, jobs, settings, webhook
from core.logging import setup_logging
from db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await init_db()
    yield


app = FastAPI(title="CV Job Matcher Bot API", version="0.1.0", lifespan=lifespan)

app.include_router(health.router, tags=["health"])
app.include_router(webhook.router, prefix="/webhook", tags=["webhook"])
app.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
app.include_router(settings.router, prefix="/settings", tags=["settings"])
