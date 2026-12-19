from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums.accounts import UserGroupEnum
from database.models.accounts import GroupModel


async def create_user_group(db: AsyncSession, name: UserGroupEnum) -> GroupModel:
    group = GroupModel(name=name)

    db.add(group)
    await db.flush()

    return group


async def get_user_group_by_name(
    db: AsyncSession, name: UserGroupEnum
) -> GroupModel | None:
    return await db.scalar(select(GroupModel).where(GroupModel.name == name))


async def get_or_create_user_group(db: AsyncSession, name: UserGroupEnum) -> GroupModel:
    group = await get_user_group_by_name(db, name)
    if group is None:
        group = await create_user_group(db, name)

    return group
