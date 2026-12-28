from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.movies import CertificationModel
from schemas.movies.certifications import CertificationBase, CertificationPartialUpdate


async def get_certification_by_id(
    db: AsyncSession, certification_id: int
) -> CertificationModel | None:
    return await db.get(CertificationModel, certification_id)


async def get_certification_by_name(
    db: AsyncSession, name: str
) -> CertificationModel | None:
    return await db.scalar(
        select(CertificationModel).where(
            func.lower(CertificationModel.name) == name.lower()
        )
    )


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


async def create_certification_by_data(
    db: AsyncSession, certification_data: CertificationBase
) -> CertificationModel:
    certification = CertificationModel(**certification_data.model_dump())

    db.add(certification)
    await db.flush()

    return certification


async def update_certification(
    db: AsyncSession,
    certification_data: CertificationPartialUpdate,
    certification: CertificationModel,
) -> CertificationModel:
    name = certification_data.name

    if name is not None:
        certification.name = name
        await db.flush()

    return certification


async def delete_certification_model(
    db: AsyncSession, certification: CertificationModel
) -> None:
    await db.delete(certification)
    await db.flush()
