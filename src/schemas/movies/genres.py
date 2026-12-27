from typing import Sequence

from pydantic import BaseModel, ConfigDict, Field


class GenreBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)

    model_config = ConfigDict(str_strip_whitespace=True)


class GenreInfo(GenreBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class GenreDetailedInfo(GenreInfo):
    amount_of_movies: int


class PaginatedGenreDetailed(BaseModel):
    genres: Sequence[GenreDetailedInfo]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int


class GenrePartialUpdate(BaseModel):
    name: str | None = Field(min_length=1, max_length=255, default=None)

    model_config = ConfigDict(str_strip_whitespace=True)
