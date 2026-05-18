from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas import UserProfileResponse
from db.repositories import get_or_create_user
from db.session import get_session

router = APIRouter()


@router.get("/{telegram_id}", response_model=UserProfileResponse)
async def get_user_profile(
    telegram_id: int,
    session: AsyncSession = Depends(get_session),
) -> UserProfileResponse:
    user = await get_or_create_user(session, telegram_id)
    cv = user.cv
    if not cv:
        return UserProfileResponse(telegram_id=telegram_id, has_cv=False)
    return UserProfileResponse(
        telegram_id=telegram_id,
        name=cv.name,
        role=cv.role,
        level=cv.level,
        years_exp=cv.years_exp,
        primary_stack=cv.primary_stack,
        has_cv=True,
    )


@router.post("/scan/trigger/{telegram_id}")
async def trigger_scan(
    telegram_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    from services.scraper import run_scan_for_user

    await get_or_create_user(session, telegram_id)
    result = await run_scan_for_user(session, telegram_id)
    return {
        "fetched": result.fetched,
        "new_saved": result.new_saved,
        "matched_filters": result.matched_filters,
        "sites": result.sites_scanned,
    }
