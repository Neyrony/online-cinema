from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import DirectorModel


async def get_directors_with_pagination(
    db: AsyncSession, skip: int, limit: int
) -> Sequence[DirectorModel]:
    return (
        await db.scalars(
            select(DirectorModel).order_by(DirectorModel.id).offset(skip).limit(limit)
        )
    ).all()


async def get_amount_of_directors(db: AsyncSession) -> int:
    return await db.scalar(select(func.count(DirectorModel.id))) or 0
