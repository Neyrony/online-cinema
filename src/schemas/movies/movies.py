from decimal import Decimal
from typing import Sequence, Any

from pydantic import BaseModel, Field, ConfigDict, field_validator
from pydantic_core.core_schema import ValidationInfo

from schemas.movies.actors import ActorInfo
from schemas.movies.certifications import CertificationInfo
from schemas.movies.directors import DirectorInfo
from schemas.movies.genres import GenreInfo


class MovieBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    year: int
    time: int = Field(gt=0)
    imdb: float = Field(ge=0, le=10)
    votes: int = Field(ge=0)
    meta_score: float | None = Field(ge=0, le=100, default=None)
    gross: float | None = Field(ge=0, default=None)
    description: str
    price: Decimal = Field(max_digits=10, decimal_places=2, ge=0)


class MovieCreate(MovieBase):
    certification_id: int
    genre_ids: list[int] = Field(min_length=1)
    actor_ids: list[int] = Field(min_length=1)
    director_ids: list[int] = Field(min_length=1)

    model_config = ConfigDict(str_strip_whitespace=True)


class MovieDetails(MovieBase):
    id: int
    certification: CertificationInfo
    genres: Sequence[GenreInfo]
    actors: Sequence[ActorInfo] = Field(validation_alias="stars")
    directors: Sequence[DirectorInfo]

    model_config = ConfigDict(from_attributes=True)


class MovieDetailsWithAvgRating(MovieDetails):
    avg_rating: float | None


class MovieDetailsWithUUID(MovieDetails):
    uuid: str


class PaginatedMovieDetailed(BaseModel):
    movies: Sequence[MovieDetails]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int


class MoviePartialUpdate(BaseModel):
    name: str | None = Field(min_length=1, max_length=255, default=None)
    year: int | None = None
    time: int | None = Field(gt=0, default=None)
    imdb: float | None = Field(ge=0, le=10, default=None)
    votes: int | None = Field(ge=0, default=None)
    meta_score: float | None = Field(ge=0, le=100, default=None)
    gross: float | None = Field(ge=0, default=None)
    description: str | None = Field(min_length=1, default=None)
    price: Decimal | None = Field(max_digits=10, decimal_places=2, ge=0, default=None)
    certification_id: int | None = None
    genre_ids: list[int] | None = Field(min_length=1, default=None)
    actor_ids: list[int] | None = Field(min_length=1, default=None)
    director_ids: list[int] | None = Field(min_length=1, default=None)

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator(
        "name",
        "year",
        "time",
        "imdb",
        "votes",
        "description",
        "price",
        "certification_id",
        "genre_ids",
        "actor_ids",
        "director_ids",
        mode="after",
    )
    @classmethod
    def check_not_null(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None:
            raise ValueError(f"{info.field_name} cannot be null")
        return value
