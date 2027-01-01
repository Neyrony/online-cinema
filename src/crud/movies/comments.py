from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import CommentModel, CommentReactionModel
from schemas.movies.comments import CommentCreate


async def get_comments_with_pagination(
    db: AsyncSession, skip: int, limit: int, movie_id: int
) -> Sequence[CommentModel]:
    return (
        await db.scalars(
            select(CommentModel)
            .where(CommentModel.movie_id == movie_id)
            .order_by(CommentModel.created_at.desc(), CommentModel.id.desc())
            .offset(skip)
            .limit(limit)
        )
    ).all()


async def get_amount_of_comments(db: AsyncSession, movie_id: int) -> int:
    return (
        await db.scalar(
            select(func.count(CommentModel.id)).where(CommentModel.movie_id == movie_id)
        )
        or 0
    )


async def get_comment_by_id(db: AsyncSession, comment_id: int) -> CommentModel | None:
    return await db.get(CommentModel, comment_id)


async def fetch_comment_user_field(
    db: AsyncSession, comment: CommentModel
) -> CommentModel:
    await db.refresh(comment, attribute_names=["user"])
    return comment


async def create_comment_model(
    db: AsyncSession,
    comment_data: CommentCreate,
    movie_id: int,
    user_id: int,
    parent_id: int | None = None,
) -> CommentModel:
    comment = CommentModel(
        **comment_data.model_dump(exclude_unset=True),
        user_id=user_id,
        movie_id=movie_id,
        parent_id=parent_id
    )

    db.add(comment)
    await db.flush()
    await db.refresh(comment, attribute_names=["created_at"])

    return comment


async def delete_comment_model(db: AsyncSession, comment: CommentModel) -> None:
    await db.delete(comment)
    await db.flush()


async def comment_create_or_delete_reaction(
    db: AsyncSession, user_id: int, comment_id: int, is_liked: bool
) -> bool:
    comment_reaction = await db.scalar(
        select(CommentReactionModel).where(
            CommentReactionModel.comment_id == comment_id,
            CommentReactionModel.user_id == user_id,
        )
    )

    if comment_reaction is not None:
        if comment_reaction.is_liked == is_liked:
            await db.delete(comment_reaction)
            return False
        comment_reaction.is_liked = is_liked
        return True

    comment_reaction = CommentReactionModel(
        user_id=user_id, comment_id=comment_id, is_liked=is_liked
    )
    db.add(comment_reaction)

    return True
