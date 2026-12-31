from typing import Annotated

from fastapi import Depends, HTTPException, status

from config.dependencies import SessionDep
from crud.movies.certifications import get_certification_by_id
from database.models.movies import CertificationModel


async def get_certification_or_404(
    db: SessionDep, certification_id: int
) -> CertificationModel:
    certification = await get_certification_by_id(
        db=db, certification_id=certification_id
    )

    if certification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found"
        )

    return certification


CertificationGetOr404Dep = Annotated[
    CertificationModel, Depends(get_certification_or_404)
]
