from typing import Annotated

from fastapi import Depends, HTTPException, status

from config.dependencies import SessionDep
from crud.movies.genres import get_genre_by_id
from database.models.movies import GenreModel


async def get_genre_or_404(db: SessionDep, genre_id: int) -> GenreModel:
    genre = await get_genre_by_id(db=db, genre_id=genre_id)

    if genre is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Genre not found",
        )

    return genre


GenreGetOr404Dep = Annotated[GenreModel, Depends(get_genre_or_404)]
