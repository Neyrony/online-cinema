from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import StarModel


async def get_actors_with_pagination(
    db: AsyncSession, skip: int, limit: int
) -> Sequence[StarModel]:
    return (
        await db.scalars(
            select(StarModel).order_by(StarModel.id).offset(skip).limit(limit)
        )
    ).all()


async def get_amount_of_actors(db: AsyncSession) -> int:
    return await db.scalar(select(func.count(StarModel.id))) or 0
