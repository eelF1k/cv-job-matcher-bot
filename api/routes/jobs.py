from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas import JobResponse
from db.models import Job
from db.session import get_session

router = APIRouter()


@router.get("", response_model=list[JobResponse])
async def list_jobs(
    limit: int = 20,
    session: AsyncSession = Depends(get_session),
) -> list[Job]:
    result = await session.execute(select(Job).order_by(Job.parsed_at.desc()).limit(limit))
    return list(result.scalars().all())
