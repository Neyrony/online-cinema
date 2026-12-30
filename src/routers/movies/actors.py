import math
from typing import Any

from fastapi import APIRouter, HTTPException, status, Request

from config.dependencies import SessionDep
from crud.movies.actors import (
    get_actors_with_pagination,
    get_amount_of_actors,
    get_actor_by_name,
    create_actor_by_data,
    get_actor_by_id,
    update_actor,
    delete_actor_model,
)
from pagination import PaginationDep
from permissions.users import ModeratorUserHTTPDep
from schemas.base import MessageResponse
from schemas.movies.actors import (
    PaginatedActorDetailed,
    ActorInfo,
    ActorBase,
    ActorPartialUpdate,
)

router = APIRouter(dependencies=[ModeratorUserHTTPDep])


@router.get(
    "/",
    response_model=PaginatedActorDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Actors not found"},
        }
    ),
)
async def get_actor_paginated_list(
    db: SessionDep, pagination: PaginationDep, request: Request
):
    actors = await get_actors_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
    )
    total_actors = await get_amount_of_actors(db=db)
    total_pages = math.ceil(total_actors / pagination.per_page)

    if len(actors) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Actors not found"
        )

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url_for("get_actor_paginated_list").include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url_for("get_actor_paginated_list").include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedActorDetailed(
        actors=actors,  # type: ignore[arg-type]
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_actors,
    )


@router.post(
    "/",
    response_model=ActorInfo,
    status_code=status.HTTP_201_CREATED,
    responses=dict[int | str, dict[str, Any]](
        {409: {"description": "Actor with this name already exists"}}
    ),
)
async def create_actor(db: SessionDep, actor_data: ActorBase):
    actor = await get_actor_by_name(db=db, name=actor_data.name)

    if actor is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Actor with this name already exists",
        )

    actor = await create_actor_by_data(db=db, actor_data=actor_data)

    await db.commit()

    return actor


@router.get(
    "/{actor_id}/",
    response_model=ActorInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Actor not found"},
        }
    ),
)
async def get_actor(db: SessionDep, actor_id: int):
    actor = await get_actor_by_id(db=db, actor_id=actor_id)

    if actor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Actor not found"
        )

    return actor


@router.patch(
    "/{actor_id}/",
    response_model=ActorInfo,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Actor not found"},
            409: {"description": "Actor with this name already exists"},
        }
    ),
)
async def partially_update_actor(
    db: SessionDep, actor_id: int, actor_data: ActorPartialUpdate
):
    actor = await get_actor_by_id(db=db, actor_id=actor_id)

    if actor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Actor not found"
        )

    if actor_data.name is not None:
        actor_by_name = await get_actor_by_name(db=db, name=actor_data.name)

        if actor_by_name is not None and actor_by_name.id != actor_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Actor with this name already exists",
            )

    actor = await update_actor(db=db, actor_data=actor_data, actor=actor)

    await db.commit()

    return actor


@router.delete(
    "/{actor_id}/",
    status_code=status.HTTP_200_OK,
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Actor not found"}}
    ),
)
async def delete_actor(db: SessionDep, actor_id: int):
    actor = await get_actor_by_id(db=db, actor_id=actor_id)

    if actor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Actor not found"
        )

    await delete_actor_model(db=db, actor=actor)

    await db.commit()

    return {"message": "Actor has successfully been deleted"}
