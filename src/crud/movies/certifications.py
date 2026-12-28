from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import CertificationModel


async def get_certifications_with_pagination(
    db: AsyncSession, skip: int, limit: int
) -> Sequence[CertificationModel]:
    return (
        await db.scalars(
            select(CertificationModel)
            .order_by(CertificationModel.id)
            .offset(skip)
            .limit(limit)
        )
    ).all()


async def get_amount_of_certifications(db: AsyncSession) -> int:
    return await db.scalar(select(func.count(CertificationModel.id))) or 0
