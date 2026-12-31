from typing import Sequence, Any, Literal

from sqlalchemy import (
    select,
    exists,
    func,
    Row,
    or_,
    Select,
    insert,
    delete,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from database.models.accounts import UserModel
from database.models.movies import (
    MovieModel,
    DirectorModel,
    GenreModel,
    StarModel,
    CertificationModel,
    MovieRateModel,
    users_favorite_movies_table,
    MovieReactionModel,
)
from schemas.movies.movies import MovieQueryParams, MovieRateBase

SORT_MAPPING = {
    "price": MovieModel.price,
    "year": MovieModel.year,
    "votes": MovieModel.votes,
}

MovieSelectinRelation = Literal[
    "genres",
    "stars",
    "directors",
    "comments",
    "reactions",
    "movie_rates",
    "users_favorite",
]

MovieJoinedRelation = Literal["certification"]


async def is_movie_by_certification_exists(
    db: AsyncSession, certification_id: int
) -> bool:
    return bool(
        await db.scalar(
            select(exists().where(MovieModel.certification_id == certification_id))
        )
    )


def movie_query_filtered_stm(
    to_select: Select,
    query_filter: MovieQueryParams,
    user_id: int | None = None,
) -> Select[Any]:
    stm = to_select

    if user_id is not None:
        stm = stm.where(MovieModel.users_favorite.any(UserModel.id == user_id))

    if query_filter.year_from is not None:
        stm = stm.where(MovieModel.year >= query_filter.year_from)

    if query_filter.year_to is not None:
        stm = stm.where(MovieModel.year <= query_filter.year_to)

    if query_filter.imdb_from is not None:
        stm = stm.where(MovieModel.imdb >= query_filter.imdb_from)

    if query_filter.imdb_to is not None:
        stm = stm.where(MovieModel.imdb <= query_filter.imdb_to)

    if query_filter.genre_ids is not None:
        stm = stm.where(
            MovieModel.genres.any(GenreModel.id.in_(query_filter.genre_ids))
        )

    if query_filter.q is not None:
        q = f"%{query_filter.q}%"
        stm = stm.where(
            or_(
                MovieModel.name.ilike(q),
                MovieModel.description.ilike(q),
                MovieModel.stars.any(StarModel.name.ilike(q)),
                MovieModel.directors.any(DirectorModel.name.ilike(q)),
            ),
        )

    return stm


async def get_movies_with_pagination(
    db: AsyncSession,
    query_filter: MovieQueryParams,
    skip: int,
    limit: int,
    user_id: int | None = None,
) -> Sequence[MovieModel]:
    stm = movie_query_filtered_stm(select(MovieModel), query_filter, user_id)

    sort = (
        SORT_MAPPING[query_filter.sort].asc()
        if query_filter.sort_order == "asc"
        else SORT_MAPPING[query_filter.sort].desc()
    )

    stm = (
        stm.options(
            selectinload(MovieModel.genres),
            selectinload(MovieModel.stars),
            selectinload(MovieModel.directors),
            joinedload(
                MovieModel.certification,
            ),
        )
        .order_by(sort, MovieModel.id.desc())
        .offset(skip)
        .limit(limit)
    )

    return (await db.scalars(stm)).all()


async def get_amount_of_movies(
    db: AsyncSession,
    query_filter: MovieQueryParams,
    user_id: int | None = None,
) -> int:
    stm = movie_query_filtered_stm(
        select(func.count(MovieModel.id)), query_filter, user_id
    )

    return (await db.scalar(stm)) or 0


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


async def get_movie_by_id(
    db: AsyncSession,
    movie_id: int,
    selectin_list: list[MovieSelectinRelation] | None = None,
    joined_list: list[MovieJoinedRelation] | None = None,
) -> MovieModel | None:
    options = []

    if selectin_list is not None:
        for column in selectin_list:
            options.append(selectinload(getattr(MovieModel, column)))

    if joined_list is not None:
        for column in joined_list:
            options.append(joinedload(getattr(MovieModel, column)))

    return await db.get(MovieModel, movie_id, options=options)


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
        certification=certification,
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


async def delete_or_add_movie_favorite(
    db: AsyncSession, movie_id: int, user_id: int
) -> bool:
    result = await db.scalar(
        delete(users_favorite_movies_table)
        .where(
            users_favorite_movies_table.c.movie_id == movie_id,
            users_favorite_movies_table.c.user_id == user_id,
        )
        .returning(users_favorite_movies_table.c.movie_id)
    )

    if result is not None:
        return False

    await db.execute(
        insert(users_favorite_movies_table).values(movie_id=movie_id, user_id=user_id)
    )
    return True


async def movie_create_or_delete_reaction(
    db: AsyncSession, movie_id: int, user_id: int, is_liked: bool
) -> bool:
    movie_reaction = await db.scalar(
        select(MovieReactionModel).where(
            MovieReactionModel.movie_id == movie_id,
            MovieReactionModel.user_id == user_id,
        )
    )

    if movie_reaction is not None:
        if movie_reaction.is_liked == is_liked:
            await db.delete(movie_reaction)
            return False
        movie_reaction.is_liked = is_liked
        return True

    movie_reaction = MovieReactionModel(
        movie_id=movie_id, user_id=user_id, is_liked=is_liked
    )
    db.add(movie_reaction)

    return True


async def get_movie_rate_by_ids(
    db: AsyncSession, movie_id: int, user_id: int
) -> MovieRateModel | None:
    return await db.get(MovieRateModel, (movie_id, user_id))


async def movie_update_or_create_score(
    db: AsyncSession, movie_id: int, user_id: int, movie_rate_data: MovieRateBase
) -> MovieRateModel:
    movie_rate = await get_movie_rate_by_ids(db, movie_id, user_id)

    if movie_rate is None:
        movie_rate = MovieRateModel(
            **movie_rate_data.model_dump(), movie_id=movie_id, user_id=user_id
        )
        db.add(movie_rate)
    else:
        movie_rate.score = movie_rate_data.score

    await db.flush()

    return movie_rate
