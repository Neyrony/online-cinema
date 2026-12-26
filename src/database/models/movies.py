from sqlalchemy import (
    VARCHAR,
    Table,
    Column,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.models.base import Base

movies_stars_table = Table(
    "movies_stars",
    Base.metadata,
    Column("movie_id", ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True),
    Column("star_id", ForeignKey("stars.id", ondelete="CASCADE"), primary_key=True),
)


movies_genres_table = Table(
    "movies_genres",
    Base.metadata,
    Column("movie_id", ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True),
    Column("genre_id", ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True),
)


movies_directors_table = Table(
    "movies_directors",
    Base.metadata,
    Column("movie_id", ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "director_id", ForeignKey("directors.id", ondelete="CASCADE"), primary_key=True
    ),
)


users_favorite_movies_table = Table(
    "movies_user_favorites",
    Base.metadata,
    Column("movie_id", ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class StarModel(Base):
    __tablename__ = "stars"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(VARCHAR(255), unique=True)

    movies: Mapped[list["MovieModel"]] = relationship(
        back_populates="stars",
        lazy="raise",
        secondary=movies_stars_table,
        passive_deletes=True,
    )


class GenreModel(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(VARCHAR(255), unique=True)

    movies: Mapped[list["MovieModel"]] = relationship(
        back_populates="genres",
        lazy="raise",
        secondary=movies_genres_table,
        passive_deletes=True,
    )


class DirectorModel(Base):
    __tablename__ = "directors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(VARCHAR(255), unique=True)

    movies: Mapped[list["MovieModel"]] = relationship(
        back_populates="directors",
        lazy="raise",
        secondary=movies_directors_table,
        passive_deletes=True,
    )


class CertificationModel(Base):
    __tablename__ = "certifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(VARCHAR(255), unique=True)

    movies: Mapped[list["MovieModel"]] = relationship(
        back_populates="certification",
        lazy="raise",
    )
