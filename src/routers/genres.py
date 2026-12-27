import math
from typing import Any

from fastapi import APIRouter, HTTPException, status, Request

from config.dependencies import SessionDep
from crud.movies.genres import (
    get_genres_with_pagination_and_movie_count,
    get_amount_of_genres,
)
from pagination import PaginationDep
from schemas.movies.genres import PaginatedGenreDetailed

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
