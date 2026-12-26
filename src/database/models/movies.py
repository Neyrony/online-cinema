import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    VARCHAR,
    Table,
    Column,
    ForeignKey,
    Uuid,
    Numeric,
    UniqueConstraint,
    CheckConstraint,
    DateTime,
    func,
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


class CommentModel(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE")
    )
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))

    parent: Mapped["CommentModel | None"] = relationship(
        back_populates="children",
        lazy="raise",
        remote_side=[id],
    )
    children: Mapped[list["CommentModel"]] = relationship(
        back_populates="parent",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    movie: Mapped["MovieModel"] = relationship(back_populates="comments", lazy="raise")
    reactions: Mapped[list["CommentReactionModel"]] = relationship(
        back_populates="comment",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    user: Mapped["UserModel"] = relationship(back_populates="comments", lazy="raise")


class CommentReactionModel(Base):
    __tablename__ = "comment_reactions"

    comment_id: Mapped[int] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    is_liked: Mapped[bool] = mapped_column()
    comment: Mapped["CommentModel"] = relationship(
        back_populates="reactions",
        lazy="raise",
    )
    user: Mapped["UserModel"] = relationship(
        back_populates="comment_reactions",
        lazy="raise",
    )


class MovieReactionModel(Base):
    __tablename__ = "movie_reactions"

    movie_id: Mapped[int] = mapped_column(
        ForeignKey("movies.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    is_liked: Mapped[bool] = mapped_column()

    movie: Mapped["MovieModel"] = relationship(
        back_populates="reactions",
        lazy="raise",
    )
    user: Mapped["UserModel"] = relationship(
        back_populates="movie_reactions",
        lazy="raise",
    )


class MovieRateModel(Base):
    __tablename__ = "movie_rates"

    movie_id: Mapped[int] = mapped_column(
        ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    score: Mapped[int] = mapped_column()

    user: Mapped["UserModel"] = relationship(
        back_populates="movie_rates",
        lazy="raise",
    )
    movie: Mapped["MovieModel"] = relationship(
        back_populates="movie_rates",
        lazy="raise",
    )

    __table_args__ = (
        CheckConstraint("1 <= score AND score <= 10", name="ck_score_range"),
    )


class MovieModel(Base):
    __tablename__ = "movies"

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        unique=True,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )
    name: Mapped[str] = mapped_column(VARCHAR(255), index=True)
    year: Mapped[int]
    time: Mapped[int]
    imdb: Mapped[float]
    votes: Mapped[int] = mapped_column(default=0)
    meta_score: Mapped[float | None]
    gross: Mapped[float | None]
    description: Mapped[str]
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    certification_id: Mapped[int] = mapped_column(
        ForeignKey("certifications.id", ondelete="RESTRICT"),
    )

    certification: Mapped["CertificationModel"] = relationship(
        back_populates="movies",
        lazy="raise",
    )
    genres: Mapped[list["GenreModel"]] = relationship(
        back_populates="movies",
        lazy="raise",
        secondary=movies_genres_table,
        passive_deletes=True,
    )
    stars: Mapped[list["StarModel"]] = relationship(
        back_populates="movies",
        lazy="raise",
        secondary=movies_stars_table,
        passive_deletes=True,
    )
    directors: Mapped[list["DirectorModel"]] = relationship(
        back_populates="movies",
        lazy="raise",
        secondary=movies_directors_table,
        passive_deletes=True,
    )
    comments: Mapped[list["CommentModel"]] = relationship(
        back_populates="movie",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    reactions: Mapped[list["MovieReactionModel"]] = relationship(
        back_populates="movie",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    movie_rates: Mapped[list["MovieRateModel"]] = relationship(
        back_populates="movie",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    users_favorite: Mapped[list["UserModel"]] = relationship(
        back_populates="favorite_movies",
        lazy="raise",
        secondary=users_favorite_movies_table,
        passive_deletes=True,
    )

    __table_args__ = (
        UniqueConstraint("name", "year", "time", name="uq_movies_name_year_time"),
        CheckConstraint("time > 0", name="ck_movies_time_positive"),
        CheckConstraint("0 <= imdb AND imdb <= 10", name="ck_movies_imdb_range"),
        CheckConstraint(
            "meta_score IS NULL OR (0 <= meta_score AND meta_score <= 100)",
            name="ck_movies_meta_score_range",
        ),
        CheckConstraint("votes >= 0", name="ck_movies_votes_positive"),
        CheckConstraint("gross IS NULL OR gross >= 0", name="ck_movies_gross_positive"),
        CheckConstraint("price >= 0", name="ck_movies_price_non_negative"),
    )
