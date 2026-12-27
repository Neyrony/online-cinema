import math
from typing import Any

from fastapi import APIRouter, HTTPException, status, Request

from config.dependencies import SessionDep
from crud.movies.directors import (
    get_directors_with_pagination,
    get_amount_of_directors,
)
from pagination import PaginationDep
from permissions.users import ModeratorUserHTTPDep
from schemas.movies.directors import (
    PaginatedDirectorDetailed,
)

router = APIRouter(dependencies=[ModeratorUserHTTPDep])


@router.get(
    "/",
    response_model=PaginatedDirectorDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Directors not found"},
        }
    ),
)
async def get_director_paginated_list(
    db: SessionDep, pagination: PaginationDep, request: Request
):
    directors = await get_directors_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
    )
    total_directors = await get_amount_of_directors(db=db)
    total_pages = math.ceil(total_directors / pagination.per_page)

    if len(directors) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Directors not found"
        )

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url_for("get_director_paginated_list").include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url_for("get_director_paginated_list").include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedDirectorDetailed(
        directors=directors,  # type: ignore[arg-type]
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_directors,
    )
