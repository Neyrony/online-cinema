import math
from typing import Any

from fastapi import APIRouter, HTTPException, status, Request

from config.dependencies import SessionDep
from crud.movies.certifications import (
    get_amount_of_certifications,
    get_certifications_with_pagination,
    update_certification,
    get_certification_by_name,
    get_certification_by_id,
    delete_certification_model,
    create_certification_by_data,
)
from crud.movies.movies import is_movie_by_certification_exists
from pagination import PaginationDep
from permissions.users import ModeratorUserHTTPDep
from schemas.base import MessageResponse
from schemas.movies.certifications import (
    PaginatedCertificationDetailed,
    CertificationInfo,
    CertificationPartialUpdate,
    CertificationBase,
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


@router.post(
    "/",
    response_model=CertificationInfo,
    status_code=status.HTTP_201_CREATED,
    responses=dict[int | str, dict[str, Any]](
        {409: {"description": "Certification with this name already exists"}}
    ),
)
async def create_certification(db: SessionDep, certification_data: CertificationBase):
    certification = await get_certification_by_name(db=db, name=certification_data.name)

    if certification is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Certification with this name already exists",
        )

    certification = await create_certification_by_data(
        db=db, certification_data=certification_data
    )

    await db.commit()

    return certification


@router.get(
    "/{certification_id}/",
    response_model=CertificationInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Certification not found"},
        }
    ),
)
async def get_certification(db: SessionDep, certification_id: int):
    certification = await get_certification_by_id(
        db=db, certification_id=certification_id
    )

    if certification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found"
        )

    return certification


@router.patch(
    "/{certification_id}/",
    response_model=CertificationInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Certification not found"},
            409: {"description": "Certification with this name already exists"},
        }
    ),
)
async def partially_update_certification(
    db: SessionDep,
    certification_id: int,
    certification_data: CertificationPartialUpdate,
):
    certification = await get_certification_by_id(
        db=db, certification_id=certification_id
    )

    if certification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found"
        )

    if certification_data.name is not None:
        certification_by_name = await get_certification_by_name(
            db=db, name=certification_data.name
        )

        if (
            certification_by_name is not None
            and certification_by_name.id != certification_id
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Certification with this name already exists",
            )

    certification = await update_certification(
        db=db, certification_data=certification_data, certification=certification
    )

    await db.commit()

    return certification


@router.delete(
    "/{certification_id}/",
    status_code=status.HTTP_200_OK,
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Certification not found"},
            409: {
                "description": "Cannot delete certification while movies are assigned to it."
            },
        }
    ),
)
async def delete_certification(db: SessionDep, certification_id: int):
    certification = await get_certification_by_id(
        db=db, certification_id=certification_id
    )

    if certification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found"
        )

    is_movie_exist = await is_movie_by_certification_exists(
        db=db, certification_id=certification_id
    )

    if is_movie_exist:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete certification while movies are assigned to it.",
        )

    await delete_certification_model(db=db, certification=certification)

    await db.commit()

    return {"message": "Certification has successfully been deleted"}
