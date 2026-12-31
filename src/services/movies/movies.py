import math
from typing import Awaitable, Callable, Sequence, Annotated

from fastapi import HTTPException, Request, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import SessionDep
from crud.movies.movies import (
    get_movies_with_pagination,
    get_amount_of_movies,
    get_movie_by_id,
)
from database.models.movies import MovieModel
from pagination import BasePagination
from schemas.movies.movies import MovieQueryParams, PaginatedMovieDetailed


async def get_items_and_missing_ids(
    db: AsyncSession,
    item_ids: list[int],
    get_all_items_by_ids_list: Callable[[AsyncSession, list[int]], Awaitable[Sequence]],
) -> tuple:
    item_ids_set = set(item_ids)
    items = await get_all_items_by_ids_list(db, list(item_ids_set))
    found_item_ids_set = {item.id for item in items}
    missing_item_ids_list = sorted(item_ids_set - found_item_ids_set)

    return items, missing_item_ids_list


async def paginated_movie_response(
    db: AsyncSession,
    pagination: BasePagination,
    query_filter: MovieQueryParams,
    request: Request,
    user_id: int | None = None,
) -> PaginatedMovieDetailed:
    movies = await get_movies_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
        query_filter=query_filter,
        user_id=user_id,
    )

    if len(movies) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Movies not found"
        )

    total_movies = await get_amount_of_movies(
        db=db, query_filter=query_filter, user_id=user_id
    )
    total_pages = math.ceil(total_movies / pagination.per_page)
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


async def get_movie_or_404(db: SessionDep, movie_id: int) -> MovieModel:
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    return movie


MovieGetOr404Dep = Annotated[MovieModel, Depends(get_movie_or_404)]
