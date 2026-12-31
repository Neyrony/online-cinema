from typing import Annotated

from fastapi import Depends, HTTPException, status

from config.dependencies import SessionDep
from crud.movies.directors import get_director_by_id
from database.models.movies import DirectorModel


async def get_director_or_404(db: SessionDep, director_id: int) -> DirectorModel:
    director = await get_director_by_id(db=db, director_id=director_id)

    if director is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Director not found"
        )

    return director


DirectorGetOr404Dep = Annotated[DirectorModel, Depends(get_director_or_404)]
