from typing import Sequence

from pydantic import BaseModel, ConfigDict, Field


class CertificationBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)

    model_config = ConfigDict(str_strip_whitespace=True)


class CertificationInfo(CertificationBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class PaginatedCertificationDetailed(BaseModel):
    certifications: Sequence[CertificationInfo]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int


class CertificationPartialUpdate(BaseModel):
    name: str | None = Field(min_length=1, max_length=255, default=None)

    model_config = ConfigDict(str_strip_whitespace=True)
