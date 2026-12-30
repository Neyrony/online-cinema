from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import CommentModel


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
