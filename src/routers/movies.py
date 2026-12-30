import math
from typing import Any

from fastapi import APIRouter, status, HTTPException, Request
from sqlalchemy.exc import IntegrityError

from config.dependencies import SessionDep
from crud.movies.actors import get_all_actors_by_actor_ids
from crud.movies.certifications import get_certification_by_id
from crud.movies.directors import get_all_directors_by_director_ids
from crud.movies.genres import get_all_genres_by_genre_ids
from crud.movies.movies import (
    get_movie_by_year_name_time,
    create_movie_model,
    get_movie_by_id_with_avg_rating,
    get_movie_by_id,
    update_movie,
    delete_movie_model,
    get_movies_with_pagination,
    get_amount_of_movies,
)
from pagination import PaginationDep
from permissions.users import ModeratorUserHTTPDep
from schemas.base import MessageResponse
from schemas.movies.movies import (
    MovieDetails,
    MovieCreate,
    MovieDetailsWithAvgRating,
    MoviePartialUpdate,
    MovieQueryParamsDep,
    PaginatedMovieDetailed,
)
from services.movies import get_items_and_missing_ids

router = APIRouter()


@router.get(
    "/",
    response_model=PaginatedMovieDetailed,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Movies not found"}}
    ),
)
async def get_movies_paginated_list(
    db: SessionDep,
    pagination: PaginationDep,
    query_filter: MovieQueryParamsDep,
    request: Request,
):
    movies = await get_movies_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
        query_filter=query_filter,
    )
    total_movies = await get_amount_of_movies(db=db, query_filter=query_filter)
    total_pages = math.ceil(total_movies / pagination.per_page)

    if len(movies) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Movies not found"
        )

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url.include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url.include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedMovieDetailed(
        movies=movies,  # type: ignore[arg-type]
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_movies,
    )


@router.post(
    "/",
    responses=dict[int | str, dict[str, Any]](
        {
            409: {
                "description": "Movie with this name, year and time already exists "
                "or conflict with the current state "
                "of related records appeared"
            },
            400: {
                "description": "Genre, actor, director or certification "
                "with provided ids wasn't found"
            },
        }
    ),
    status_code=status.HTTP_201_CREATED,
    response_model=MovieDetails,
    dependencies=[ModeratorUserHTTPDep],
)
async def create_movie(db: SessionDep, movie_data: MovieCreate):
    movie_data_dict = movie_data.model_dump()
    movie = await get_movie_by_year_name_time(
        db=db, name=movie_data.name, year=movie_data.year, time=movie_data.time
    )

    if movie is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Movie with this name, year and time already exists",
        )

    genres, missing_genre_ids_list = await get_items_and_missing_ids(
        db=db,
        item_ids=movie_data_dict.pop("genre_ids"),
        get_all_items_by_ids_list=get_all_genres_by_genre_ids,
    )

    if missing_genre_ids_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Genre ids not found: {missing_genre_ids_list}",
        )

    actors, missing_actor_ids_list = await get_items_and_missing_ids(
        db=db,
        item_ids=movie_data_dict.pop("actor_ids"),
        get_all_items_by_ids_list=get_all_actors_by_actor_ids,
    )

    if missing_actor_ids_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Actor ids not found: {missing_actor_ids_list}",
        )

    directors, missing_director_ids_list = await get_items_and_missing_ids(
        db=db,
        item_ids=movie_data_dict.pop("director_ids"),
        get_all_items_by_ids_list=get_all_directors_by_director_ids,
    )

    if missing_director_ids_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Director ids not found: {missing_director_ids_list}",
        )

    certification = await get_certification_by_id(
        db=db, certification_id=movie_data_dict.pop("certification_id")
    )
    if certification is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Certification with this id is not found",
        )

    try:
        movie = await create_movie_model(
            db=db,
            movie_data=movie_data_dict,
            genres=genres,
            actors=actors,
            directors=directors,
            certification=certification,
        )

        await db.commit()
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Movie could not be created due to "
            "a conflict with the current state "
            "of related records.",
        )

    return movie


@router.get(
    "/{movie_id}/",
    response_model=MovieDetailsWithAvgRating,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Movie not found"}}
    ),
)
async def get_movie(db: SessionDep, movie_id: int):
    row = await get_movie_by_id_with_avg_rating(db=db, movie_id=movie_id)

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    movie = row.MovieModel
    movie.avg_rating = row.avg_rating

    return movie


@router.patch(
    "/{movie_id}/",
    response_model=MovieDetails,
    responses=dict[int | str, dict[str, Any]](
        {
            400: {
                "description": "Genre, actor, director or certification "
                "with provided ids wasn't found"
            },
            404: {"description": "Movie not found"},
            409: {
                "description": "Movie could not be updated due to "
                "a conflict with the current state "
                "of related records."
            },
        }
    ),
    dependencies=[ModeratorUserHTTPDep],
)
async def partially_update_movie(
    db: SessionDep, movie_id: int, movie_data: MoviePartialUpdate
):
    movie_data_dict = movie_data.model_dump(exclude_unset=True)
    related_data_dict = {}
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    genres_ids = movie_data_dict.pop("genre_ids", None)
    if genres_ids is not None:
        genres, missing_genre_ids_list = await get_items_and_missing_ids(
            db=db,
            item_ids=genres_ids,
            get_all_items_by_ids_list=get_all_genres_by_genre_ids,
        )

        if missing_genre_ids_list:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Genre ids not found: {missing_genre_ids_list}",
            )

        related_data_dict["genres"] = genres

    actor_ids = movie_data_dict.pop("actor_ids", None)

    if actor_ids is not None:
        actors, missing_actor_ids_list = await get_items_and_missing_ids(
            db=db,
            item_ids=actor_ids,
            get_all_items_by_ids_list=get_all_actors_by_actor_ids,
        )

        if missing_actor_ids_list:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Actor ids not found: {missing_actor_ids_list}",
            )

        related_data_dict["stars"] = actors

    director_ids = movie_data_dict.pop("director_ids", None)

    if director_ids is not None:
        directors, missing_director_ids_list = await get_items_and_missing_ids(
            db=db,
            item_ids=director_ids,
            get_all_items_by_ids_list=get_all_directors_by_director_ids,
        )

        if missing_director_ids_list:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Director ids not found: {missing_director_ids_list}",
            )

        related_data_dict["directors"] = directors

    certification_id = movie_data_dict.pop("certification_id", None)

    if certification_id is not None:
        certification = await get_certification_by_id(
            db=db, certification_id=certification_id
        )
        if certification is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Certification with this id is not found",
            )

        related_data_dict["certification"] = certification

    try:
        movie = await update_movie(
            db=db, movie=movie, movie_data=movie_data_dict | related_data_dict
        )
        await db.commit()
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Movie could not be updated due to "
            "a conflict with the current state "
            "of related records.",
        )

    return movie


@router.delete(
    "/{movie_id}/",
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Movie not found"}}
    ),
    dependencies=[ModeratorUserHTTPDep],
)
async def delete_movie(
    db: SessionDep,
    movie_id: int,
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found"
        )

    await delete_movie_model(db=db, movie=movie)
    await db.commit()

    return {"message": "Movie has successfully been deleted"}
