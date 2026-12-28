from typing import Sequence

from sqlalchemy import select, exists, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import (
    MovieModel,
    DirectorModel,
    GenreModel,
    StarModel,
    CertificationModel,
)


async def is_movie_by_certification_exists(
    db: AsyncSession, certification_id: int
) -> bool:
    return bool(
        await db.scalar(
            select(exists().where(MovieModel.certification_id == certification_id))
        )
    )


async def get_movie_by_year_name_time(
    db: AsyncSession, name: str, year: int, time: int
) -> MovieModel | None:
    return await db.scalar(
        select(MovieModel).where(
            func.lower(MovieModel.name) == name.lower(),
            MovieModel.year == year,
            MovieModel.time == time,
        )
    )


async def create_movie_model(
    db: AsyncSession,
    movie_data: dict,
    genres: Sequence[GenreModel],
    actors: Sequence[StarModel],
    directors: Sequence[DirectorModel],
    certification: CertificationModel,
) -> MovieModel:
    movie = MovieModel(
        **movie_data,
        genres=list(genres),
        stars=list(actors),
        directors=list(directors),
        certification=certification
    )

    db.add(movie)
    await db.flush()

    return movie
