import math
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status

from config.dependencies import SessionDep
from crud.movies.comments import get_comments_with_pagination, get_amount_of_comments
from crud.movies.movies import get_movie_by_id
from pagination import PaginationDep
from schemas.movies.comments import PaginatedCommentDetailed

router = APIRouter()


@router.get(
    "/movies/{movie_id}/comments/",
    response_model=PaginatedCommentDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Movie or comment not found"},
        }
    ),
)
async def get_movie_comments_paginated_list(
    db: SessionDep, movie_id: int, pagination: PaginationDep, request: Request
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    comments = await get_comments_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
        movie_id=movie.id,
    )
    total_comments = await get_amount_of_comments(db=db, movie_id=movie.id)
    total_pages = math.ceil(total_comments / pagination.per_page)

    if len(comments) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comments not found"
        )

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url_for(
                "get_movie_comments_paginated_list", movie_id=movie.id
            ).include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url_for(
                "get_movie_comments_paginated_list", movie_id=movie.id
            ).include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedCommentDetailed(
        comments=comments,  # type: ignore[arg-type]
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_comments,
    )
