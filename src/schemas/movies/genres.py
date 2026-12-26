from typing import Sequence

from pydantic import BaseModel, ConfigDict


class GenreBase(BaseModel):
    name: str


class GenreInfo(GenreBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class GenreDetailedInfo(GenreInfo):
    amount_of_movies: int


class PaginatedGenresDetailed(BaseModel):
    genres: Sequence[GenreDetailedInfo]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int
