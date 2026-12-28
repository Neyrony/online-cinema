from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import GenreModel, movies_genres_table
from schemas.movies.genres import GenreBase, GenrePartialUpdate


async def get_genre_by_id(db: AsyncSession, genre_id: int) -> GenreModel | None:
    return await db.get(GenreModel, genre_id)


async def get_genre_by_name(db: AsyncSession, name: str) -> GenreModel | None:
    return await db.scalar(
        select(GenreModel).where(func.lower(GenreModel.name) == name.lower())
    )


async def get_genres_with_pagination_and_movie_count(
    db: AsyncSession, skip: int, limit: int
) -> Sequence:
    return (
        await db.execute(
            select(
                GenreModel.id,
                GenreModel.name,
                func.count(movies_genres_table.c.movie_id).label("amount_of_movies"),
            )
            .outerjoin(
                movies_genres_table, GenreModel.id == movies_genres_table.c.genre_id
            )
            .group_by(GenreModel.id, GenreModel.name)
            .order_by(GenreModel.id)
            .offset(skip)
            .limit(limit)
        )
    ).all()


async def get_amount_of_genres(db: AsyncSession) -> int:
    return await db.scalar(select(func.count(GenreModel.id))) or 0


async def create_genre_by_data(db: AsyncSession, genre_data: GenreBase) -> GenreModel:
    genre = GenreModel(**genre_data.model_dump())

    db.add(genre)
    await db.flush()

    return genre


async def update_genre(
    db: AsyncSession, genre: GenreModel, genre_data: GenrePartialUpdate
) -> GenreModel:
    name = genre_data.name

    if name is not None:
        genre.name = name
        await db.flush()

    return genre


async def delete_genre_model(db: AsyncSession, genre: GenreModel) -> None:
    await db.delete(genre)
    await db.flush()


async def get_all_genres_by_genre_ids(
    db: AsyncSession, genre_ids: list[int]
) -> Sequence[GenreModel]:
    return (
        await db.scalars(select(GenreModel).where(GenreModel.id.in_(genre_ids)))
    ).all()
