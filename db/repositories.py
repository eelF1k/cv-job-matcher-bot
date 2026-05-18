from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import CV, CVImproverSettings, User, UserSettings


async def get_or_create_user(session: AsyncSession, telegram_id: int) -> User:
    result = await session.execute(
        select(User)
        .where(User.telegram_id == telegram_id)
        .options(
            selectinload(User.settings),
            selectinload(User.cv),
            selectinload(User.improver_settings),
        )
    )
    user = result.scalar_one_or_none()
    if user:
        return user

    user = User(telegram_id=telegram_id)
    session.add(user)
    await session.flush()

    session.add(UserSettings(user_id=user.id))
    session.add(CVImproverSettings(user_id=user.id))
    await session.flush()
    await session.refresh(user, ["settings", "cv", "improver_settings"])
    return user


async def get_user_cv(session: AsyncSession, user_id: int) -> CV | None:
    result = await session.execute(select(CV).where(CV.user_id == user_id))
    return result.scalar_one_or_none()
