import math
from typing import Any

from fastapi import APIRouter, HTTPException, status, Request

from config.dependencies import SessionDep
from crud.movies.genres import (
    get_genres_with_pagination_and_movie_count,
    get_amount_of_genres,
    get_genre_by_name,
    create_genre_by_data,
    get_genre_by_id,
    update_genre,
    delete_genre_model,
)
from pagination import PaginationDep
from permissions.users import ModeratorUserHTTPDep
from schemas.base import MessageResponse
from schemas.movies.genres import (
    PaginatedGenreDetailed,
    GenreInfo,
    GenreBase,
    GenrePartialUpdate,
)

router = APIRouter()


@router.get(
    "/",
    response_model=PaginatedGenreDetailed,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Genres not found"}}
    ),
)
async def get_genre_paginated_list(
    db: SessionDep, pagination: PaginationDep, request: Request
):
    genres = await get_genres_with_pagination_and_movie_count(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
    )
    total_genres = await get_amount_of_genres(db=db)
    total_pages = math.ceil(total_genres / pagination.per_page)

    if len(genres) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Genres not found"
        )

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url_for("get_genre_paginated_list").include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url_for("get_genre_paginated_list").include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedGenreDetailed(
        genres=genres,
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_genres,
    )


@router.post(
    "/",
    response_model=GenreInfo,
    status_code=status.HTTP_201_CREATED,
    responses=dict[int | str, dict[str, Any]](
        {409: {"description": "Genre with this name already exists"}}
    ),
    dependencies=[ModeratorUserHTTPDep],
)
async def create_genre(
    db: SessionDep,
    genre_data: GenreBase,
):
    genre = await get_genre_by_name(db=db, name=genre_data.name)

    if genre is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Genre with this name already exists",
        )

    genre = await create_genre_by_data(db=db, genre_data=genre_data)

    await db.commit()

    return genre


@router.get(
    "/{genre_id}/",
    response_model=GenreInfo,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Genre not found"}}
    ),
    dependencies=[ModeratorUserHTTPDep],
)
async def get_genre(
    db: SessionDep,
    genre_id: int,
):
    genre = await get_genre_by_id(db=db, genre_id=genre_id)

    if genre is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Genre not found",
        )

    return genre


@router.patch(
    "/{genre_id}/",
    response_model=GenreInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Genre not found"},
            409: {"description": "Genre with this name already exists"},
        }
    ),
    dependencies=[ModeratorUserHTTPDep],
)
async def partially_update_genre(
    db: SessionDep, genre_id: int, genre_data: GenrePartialUpdate
):
    genre = await get_genre_by_id(db=db, genre_id=genre_id)

    if genre is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Genre not found",
        )

    if genre_data.name is not None:
        genre_by_name = await get_genre_by_name(db=db, name=genre_data.name)

        if genre_by_name is not None and genre_by_name.id != genre.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Genre with this name already exists",
            )

    genre = await update_genre(db=db, genre=genre, genre_data=genre_data)

    await db.commit()

    return genre


@router.delete(
    "/{genre_id}/",
    status_code=status.HTTP_200_OK,
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Genre not found"}}
    ),
    dependencies=[ModeratorUserHTTPDep],
)
async def delete_genre(db: SessionDep, genre_id: int):
    genre = await get_genre_by_id(db=db, genre_id=genre_id)

    if genre is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Genre not found"
        )

    await delete_genre_model(db=db, genre=genre)

    await db.commit()

    return {"message": "Genre has successfully been deleted"}
