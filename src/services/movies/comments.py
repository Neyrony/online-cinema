from typing import Annotated

from fastapi import HTTPException, status, Depends

from config.dependencies import SessionDep
from crud.movies.comments import get_comment_by_id
from database.models.movies import CommentModel
from services.movies.movies import MovieGetOr404Dep


async def get_comment_or_404(
    db: SessionDep,
    comment_id: int,
    movie: MovieGetOr404Dep,
) -> CommentModel:
    comment = await get_comment_by_id(db=db, comment_id=comment_id)

    if comment is None or comment.movie_id != movie.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    return comment


CommentGetOr404Dep = Annotated[CommentModel, Depends(get_comment_or_404)]
