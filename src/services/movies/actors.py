from typing import Annotated

from fastapi import Depends, HTTPException, status

from config.dependencies import SessionDep
from crud.movies.actors import get_actor_by_id
from database.models.movies import StarModel


async def get_actor_or_404(db: SessionDep, actor_id: int) -> StarModel:
    actor = await get_actor_by_id(db=db, actor_id=actor_id)

    if actor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Actor not found"
        )

    return actor


ActorGetOr404Dep = Annotated[StarModel, Depends(get_actor_or_404)]
