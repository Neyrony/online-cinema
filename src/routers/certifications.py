import math
from typing import Any

from fastapi import APIRouter, HTTPException, status, Request

from config.dependencies import SessionDep
from crud.movies.certifications import (
    get_amount_of_certifications,
    get_certifications_with_pagination,
)
from pagination import PaginationDep
from permissions.users import ModeratorUserHTTPDep
from schemas.movies.certifications import (
    PaginatedCertificationDetailed,
)

router = APIRouter(dependencies=[ModeratorUserHTTPDep])


@router.get(
    "/",
    response_model=PaginatedCertificationDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Certifications not found"},
        }
    ),
)
async def get_certification_paginated_list(
    db: SessionDep, pagination: PaginationDep, request: Request
):
    certifications = await get_certifications_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
    )
    total_certifications = await get_amount_of_certifications(db=db)
    total_pages = math.ceil(total_certifications / pagination.per_page)

    if len(certifications) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Certifications not found"
        )

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url_for("get_certification_paginated_list").include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url_for("get_certification_paginated_list").include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedCertificationDetailed(
        certifications=certifications,  # type: ignore[arg-type]
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_certifications,
    )
