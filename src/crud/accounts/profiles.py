from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.accounts import ProfileModel
from schemas.accounts.profiles import ProfileUpdateWithoutAvatar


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


async def update_profile(
    db: AsyncSession, profile: ProfileModel, profile_data: ProfileUpdateWithoutAvatar
) -> ProfileModel:
    for key, value in profile_data.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)

    await db.flush()

    return profile


async def update_profile_avatar(
    db: AsyncSession, profile: ProfileModel, avatar_key: str
) -> ProfileModel:
    profile.avatar = avatar_key
    await db.flush()

    return profile
