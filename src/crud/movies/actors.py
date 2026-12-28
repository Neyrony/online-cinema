from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import StarModel
from schemas.movies.actors import ActorBase, ActorPartialUpdate


async def get_actor_by_id(db: AsyncSession, actor_id: int) -> StarModel | None:
    return await db.get(StarModel, actor_id)


async def get_actor_by_name(db: AsyncSession, name: str) -> StarModel | None:
    return await db.scalar(
        select(StarModel).where(func.lower(StarModel.name) == name.lower())
    )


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


async def create_actor_by_data(db: AsyncSession, actor_data: ActorBase) -> StarModel:
    actor = StarModel(**actor_data.model_dump())

    db.add(actor)
    await db.flush()

    return actor


async def update_actor(
    db: AsyncSession, actor_data: ActorPartialUpdate, actor: StarModel
) -> StarModel:
    name = actor_data.name

    if name is not None:
        actor.name = name
        await db.flush()

    return actor


async def delete_actor_model(db: AsyncSession, actor: StarModel) -> None:
    await db.delete(actor)
    await db.flush()


async def get_all_actors_by_actor_ids(
    db: AsyncSession, actor_ids: list[int]
) -> Sequence[StarModel]:
    return (
        await db.scalars(select(StarModel).where(StarModel.id.in_(actor_ids)))
    ).all()
