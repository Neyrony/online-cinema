from decimal import Decimal
from typing import Sequence, Any, Literal, Annotated, Self

from fastapi import Query
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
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


class MovieQueryParams(BaseModel):
    year_from: int | None = None
    year_to: int | None = None
    imdb_from: float | None = Field(ge=0, le=10, default=None)
    imdb_to: float | None = Field(ge=0, le=10, default=None)
    genre_ids: list[int] | None = Field(min_length=1, default=None)
    sort: Literal["price", "year", "votes"] = "year"
    sort_order: Literal["asc", "desc"] = "desc"
    q: str | None = Field(min_length=1, default=None)

    model_config = ConfigDict(str_strip_whitespace=True)

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if (
            self.year_from is not None
            and self.year_to is not None
            and self.year_to < self.year_from
        ):
            raise ValueError("year_to cannot be less than year_from")

        if (
            self.imdb_from is not None
            and self.imdb_to is not None
            and self.imdb_to < self.imdb_from
        ):
            raise ValueError("imdb_to cannot be less than imdb_from")

        return self


MovieQueryParamsDep = Annotated[MovieQueryParams, Query()]


class MovieFavoriteResponse(BaseModel):
    is_favorite: bool


class MovieLikeResponse(BaseModel):
    is_liked: bool


class MovieDislikeResponse(BaseModel):
    is_disliked: bool


class MovieRateBase(BaseModel):
    score: int = Field(ge=1, le=10)


class MovieRateResponse(MovieRateBase):
    movie_id: int

    model_config = ConfigDict(from_attributes=True)
