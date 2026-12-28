from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import DirectorModel
from schemas.movies.directors import DirectorPartialUpdate, DirectorBase


async def get_director_by_id(
    db: AsyncSession, director_id: int
) -> DirectorModel | None:
    return await db.get(DirectorModel, director_id)


async def get_director_by_name(db: AsyncSession, name: str) -> DirectorModel | None:
    return await db.scalar(
        select(DirectorModel).where(func.lower(DirectorModel.name) == name.lower())
    )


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


async def create_director_by_data(
    db: AsyncSession, director_data: DirectorBase
) -> DirectorModel:
    director = DirectorModel(**director_data.model_dump())

    db.add(director)
    await db.flush()

    return director


async def update_director(
    db: AsyncSession, director_data: DirectorPartialUpdate, director: DirectorModel
) -> DirectorModel:
    name = director_data.name

    if name is not None:
        director.name = name
        await db.flush()

    return director


async def delete_director_model(db: AsyncSession, director: DirectorModel) -> None:
    await db.delete(director)
    await db.flush()


async def get_all_directors_by_director_ids(
    db: AsyncSession, director_ids: list[int]
) -> Sequence[DirectorModel]:
    return (
        await db.scalars(
            select(DirectorModel).where(DirectorModel.id.in_(director_ids))
        )
    ).all()
