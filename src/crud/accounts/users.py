from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from database.enums.accounts import UserGroupEnum
from database.models.accounts import GroupModel, UserModel
from schemas.accounts.users import UserCreate


async def create_user(
    db: AsyncSession, user_data: UserCreate, group_id: int
) -> UserModel:
    user = UserModel(**user_data.model_dump(), group_id=group_id)

    db.add(user)
    await db.flush()
    await db.refresh(user)

    return user


async def get_user_by_id(db: AsyncSession, user_id: int) -> UserModel | None:
    return await db.get(UserModel, user_id)


async def get_user_by_email(db: AsyncSession, email: str) -> UserModel | None:
    return await db.scalar(select(UserModel).where(UserModel.email == email))


async def set_user_active(db: AsyncSession, user: UserModel) -> UserModel:
    user.is_active = True
    await db.flush()
    await db.refresh(user, attribute_names=["updated_at", "group"])

    return user


async def change_user_password(
    db: AsyncSession, user: UserModel, new_password: str
) -> UserModel:
    user.password = new_password
    await db.flush()

    return user


async def get_users_with_pagination(
    db: AsyncSession, skip: int, limit: int
) -> Sequence[UserModel]:
    return (
        await db.scalars(
            select(UserModel)
            .options(joinedload(UserModel.group))
            .order_by(UserModel.id)
            .offset(skip)
            .limit(limit)
        )
    ).all()


async def get_amount_of_user(db: AsyncSession) -> int:
    return await db.scalar(select(func.count(UserModel.id))) or 0


async def set_user_group(db: AsyncSession, user: UserModel, group_id: int) -> UserModel:
    user.group_id = group_id
    await db.flush()
    await db.refresh(user, attribute_names=["updated_at", "group"])

    return user


async def create_user_group(db: AsyncSession, name: UserGroupEnum) -> GroupModel:
    group = GroupModel(name=name)

    db.add(group)
    await db.flush()

    return group


async def get_user_group_by_name(
    db: AsyncSession, name: UserGroupEnum
) -> GroupModel | None:
    return await db.scalar(select(GroupModel).where(GroupModel.name == name))


async def get_user_group_by_id(db: AsyncSession, group_id: int) -> GroupModel | None:
    return await db.get(GroupModel, group_id)


async def get_or_create_user_group(db: AsyncSession, name: UserGroupEnum) -> GroupModel:
    group = await get_user_group_by_name(db, name)
    if group is None:
        group = await create_user_group(db, name)

    return group
