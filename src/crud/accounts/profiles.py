from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.accounts import ProfileModel


async def get_profile_by_user_id(
    db: AsyncSession,
    user_id: int,
) -> ProfileModel | None:
    return await db.scalar(select(ProfileModel).where(ProfileModel.user_id == user_id))


async def create_profile_by_user_id(
    db: AsyncSession,
    user_id: int,
) -> ProfileModel:
    profile = ProfileModel(user_id=user_id)
    db.add(profile)
    await db.flush()

    return profile


async def get_or_create_profile_by_user_id(
    db: AsyncSession,
    user_id: int,
) -> ProfileModel:
    profile = await get_profile_by_user_id(db, user_id)

    if profile is None:
        profile = await create_profile_by_user_id(db, user_id)

    return profile
