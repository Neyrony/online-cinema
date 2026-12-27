from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import GenreModel, movies_genres_table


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
