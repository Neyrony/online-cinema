from sqlalchemy import select, exists
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import MovieModel


async def is_movie_by_certification_exists(
    db: AsyncSession, certification_id: int
) -> bool:
    return bool(
        await db.scalar(
            select(exists().where(MovieModel.certification_id == certification_id))
        )
    )
