import math
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status

from config.dependencies import SessionDep
from crud.accounts.users import get_user_group_by_id
from crud.movies.comments import (
    get_comments_with_pagination,
    get_amount_of_comments,
    create_comment_model,
    get_comment_by_id,
    delete_comment_model,
    comment_create_or_delete_reaction,
)
from crud.movies.movies import get_movie_by_id
from database.enums.accounts import UserGroupEnum
from pagination import PaginationDep
from permissions.users import CommonUserHTTPDep
from schemas.base import MessageResponse
from schemas.movies.comments import (
    PaginatedCommentDetailed,
    CommentDetails,
    CommentCreate,
    CommentDislikeResponse,
    CommentLikeResponse,
)

router = APIRouter()


@router.get(
    "/movies/{movie_id}/comments/",
    response_model=PaginatedCommentDetailed,
    responses=dict[int | str, dict[str, Any]](
        {
            404: {"description": "Movie or comments not found"},
        }
    ),
)
async def get_movie_comments_paginated_list(
    db: SessionDep, movie_id: int, pagination: PaginationDep, request: Request
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    comments = await get_comments_with_pagination(
        db=db,
        skip=(pagination.page - 1) * pagination.per_page,
        limit=pagination.per_page,
        movie_id=movie.id,
    )
    total_comments = await get_amount_of_comments(db=db, movie_id=movie.id)
    total_pages = math.ceil(total_comments / pagination.per_page)

    if len(comments) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comments not found"
        )

    prev_page = None
    next_page = None

    if pagination.page - 1 > 0:
        prev_page = str(
            request.url_for(
                "get_movie_comments_paginated_list", movie_id=movie.id
            ).include_query_params(
                page=pagination.page - 1, per_page=pagination.per_page
            )
        )

    if pagination.page + 1 <= total_pages:
        next_page = str(
            request.url_for(
                "get_movie_comments_paginated_list", movie_id=movie.id
            ).include_query_params(
                page=pagination.page + 1, per_page=pagination.per_page
            )
        )

    return PaginatedCommentDetailed(
        comments=comments,  # type: ignore[arg-type]
        prev_page=prev_page,
        next_page=next_page,
        total_pages=total_pages,
        total_items=total_comments,
    )


@router.post(
    "/movies/{movie_id}/comments/",
    status_code=status.HTTP_201_CREATED,
    response_model=CommentDetails,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Movie not found"}}
    ),
)
async def create_comment(
    db: SessionDep,
    user: CommonUserHTTPDep,
    comment_data: CommentCreate,
    movie_id: int,
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    comment = await create_comment_model(
        db=db, comment_data=comment_data, movie_id=movie.id, user_id=user.id
    )

    await db.commit()

    return comment


@router.delete(
    "/movies/{movie_id}/comments/{comment_id}/",
    response_model=MessageResponse,
    responses=dict[int | str, dict[str, Any]](
        {
            403: {
                "description": "Cannot delete a comment that belongs to another user."
            },
            404: {"description": "Movie or comment not found"},
            500: {"description": "User group configuration is invalid."},
        }
    ),
)
async def delete_comment(
    db: SessionDep, user: CommonUserHTTPDep, movie_id: int, comment_id: int
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    comment = await get_comment_by_id(db=db, comment_id=comment_id)

    if comment is None or comment.movie_id != movie.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    if comment.user_id != user.id:
        user_group = await get_user_group_by_id(db=db, group_id=user.group_id)

        if user_group is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="User group configuration is invalid.",
            )

        if user_group.name not in (UserGroupEnum.MODERATOR, UserGroupEnum.ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete a comment that belongs to another user.",
            )

    await delete_comment_model(db=db, comment=comment)
    await db.commit()

    return {"message": "Comment has successfully been deleted"}


@router.post(
    "/movies/{movie_id}/comments/{comment_id}/like/",
    response_model=CommentLikeResponse,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Movie or comment not found"}}
    ),
)
async def like_comment(
    db: SessionDep, user: CommonUserHTTPDep, movie_id: int, comment_id: int
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    comment = await get_comment_by_id(db=db, comment_id=comment_id)

    if comment is None or comment.movie_id != movie.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    is_liked = await comment_create_or_delete_reaction(
        db=db, comment_id=comment_id, user_id=user.id, is_liked=True
    )

    await db.commit()

    return {"is_liked": is_liked}


@router.post(
    "/movies/{movie_id}/comments/{comment_id}/dislike/",
    response_model=CommentDislikeResponse,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Movie or comment not found"}}
    ),
)
async def dislike_comment(
    db: SessionDep, user: CommonUserHTTPDep, movie_id: int, comment_id: int
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    comment = await get_comment_by_id(db=db, comment_id=comment_id)

    if comment is None or comment.movie_id != movie.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    is_disliked = await comment_create_or_delete_reaction(
        db=db, comment_id=comment_id, user_id=user.id, is_liked=False
    )

    await db.commit()

    return {"is_disliked": is_disliked}


@router.post(
    "/movies/{movie_id}/comments/{comment_id}/reply/",
    status_code=status.HTTP_201_CREATED,
    response_model=CommentDetails,
    responses=dict[int | str, dict[str, Any]](
        {404: {"description": "Movie or comment not found"}}
    ),
)
async def reply_comment(
    db: SessionDep,
    user: CommonUserHTTPDep,
    comment_data: CommentCreate,
    movie_id: int,
    comment_id: int,
):
    movie = await get_movie_by_id(db=db, movie_id=movie_id)

    if movie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie not found",
        )

    comment = await get_comment_by_id(db=db, comment_id=comment_id)

    if comment is None or comment.movie_id != movie.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    new_comment = await create_comment_model(
        db=db,
        comment_data=comment_data,
        movie_id=movie.id,
        user_id=user.id,
        parent_id=comment_id,
    )

    await db.commit()

    return new_comment
