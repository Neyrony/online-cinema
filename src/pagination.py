from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, Field


class BasePagination(BaseModel):
    page: int = Field(default=1, gt=0, description="Page number")
    per_page: int = Field(default=10, gt=0, le=20, description="How many items to show")


PaginationDep = Annotated[BasePagination, Query()]
