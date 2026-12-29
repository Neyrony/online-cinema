from typing import Sequence

from sqlalchemy import select, exists, func, Row
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from database.models.movies import (
    MovieModel,
    DirectorModel,
    GenreModel,
    StarModel,
    CertificationModel,
    MovieRateModel,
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


async def get_movie_by_id(db: AsyncSession, movie_id: int) -> MovieModel | None:
    return await db.get(MovieModel, movie_id)


async def get_movie_by_id_with_avg_rating(
    db: AsyncSession, movie_id: int
) -> Row | None:
    return (
        await db.execute(
            select(MovieModel, func.avg(MovieRateModel.score).label("avg_rating"))
            .outerjoin(MovieRateModel, MovieRateModel.movie_id == MovieModel.id)
            .where(MovieModel.id == movie_id)
            .group_by(MovieModel.id)
            .options(
                selectinload(MovieModel.genres),
                selectinload(MovieModel.directors),
                selectinload(MovieModel.stars),
                joinedload(MovieModel.certification),
            )
        )
    ).one_or_none()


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


async def update_movie(
    db: AsyncSession, movie: MovieModel, movie_data: dict
) -> MovieModel:
    for key, value in movie_data.items():
        setattr(movie, key, value)

    await db.flush()
    await db.refresh(
        movie, attribute_names=["genres", "directors", "stars", "certification"]
    )

    return movie


async def delete_movie_model(db: AsyncSession, movie: MovieModel) -> None:
    await db.delete(movie)
    await db.flush()
