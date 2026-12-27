import math
from typing import Any

from fastapi import APIRouter, HTTPException, status, Request

from config.dependencies import SessionDep
from crud.movies.directors import (
    delete_director_model,
    get_director_by_id,
    update_director,
    get_director_by_name,
    create_director_by_data,
    get_directors_with_pagination,
    get_amount_of_directors,
)
from pagination import PaginationDep
from permissions.users import ModeratorUserHTTPDep
from schemas.base import MessageResponse
from schemas.movies.directors import (
    DirectorPartialUpdate,
    DirectorInfo,
    DirectorBase,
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


@router.post(
    "/",
    response_model=DirectorInfo,
    status_code=status.HTTP_201_CREATED,
    responses=dict[int | str, dict[str, Any]](
        {409: {"description": "Director with this name already exists"}}
    ),
)
async def create_director(db: SessionDep, director_data: DirectorBase):
    director = await get_director_by_name(db=db, name=director_data.name)

    if director is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Director with this name already exists",
        )

    director = await create_director_by_data(db=db, director_data=director_data)

    await db.commit()

    return director


@router.get(
    "/{director_id}/",
    response_model=DirectorInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Director not found"},
        }
    ),
)
async def get_director(db: SessionDep, director_id: int):
    director = await get_director_by_id(db=db, director_id=director_id)

    if director is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Director not found"
        )

    return director


@router.patch(
    "/{director_id}/",
    response_model=DirectorInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Director not found"},
            409: {"description": "Director with this name already exists"},
        }
    ),
)
async def partially_update_director(
    db: SessionDep, director_id: int, director_data: DirectorPartialUpdate
):
    director = await get_director_by_id(db=db, director_id=director_id)

    if director is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Director not found"
        )

    if director_data.name is not None:
        director_by_name = await get_director_by_name(db=db, name=director_data.name)

        if director_by_name is not None and director_by_name.id != director_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Director with this name already exists",
            )

    director = await update_director(
        db=db, director_data=director_data, director=director
    )

    await db.commit()

    return director


@router.delete(
    "/{director_id}/",
    status_code=status.HTTP_200_OK,
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Director not found"}}
    ),
)
async def delete_director(db: SessionDep, director_id: int):
    director = await get_director_by_id(db=db, director_id=director_id)

    if director is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Director not found"
        )

    await delete_director_model(db=db, director=director)

    await db.commit()

    return {"message": "Director has successfully been deleted"}
