import datetime
import secrets

from sqlalchemy import VARCHAR, func, ForeignKey, Uuid, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from database.enums.accounts import UserGroupEnum, GenderEnum
from database.models.base import Base
from database.models.movies import MovieModel
from security.password import hash_password, verify_password as verify_user_password
from validation.accounts import validate_email_correctness, validate_password_strength


class GroupModel(Base):
    __tablename__ = "groups"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[UserGroupEnum] = mapped_column(unique=True)

    users: Mapped[list["UserModel"]] = relationship(
        back_populates="group", lazy="raise"
    )

    def __repr__(self) -> str:
        return f"<GroupModel(id={self.id!r}, name={self.name!r})>"


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(VARCHAR(255), unique=True, index=True)
    _hashed_password: Mapped[str] = mapped_column(VARCHAR(255))
    is_active: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="RESTRICT"))

    group: Mapped["GroupModel"] = relationship(back_populates="users", lazy="raise")
    profile: Mapped["ProfileModel | None"] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    activation_token: Mapped["ActivationTokenModel | None"] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    password_reset_token: Mapped["ResetTokenModel | None"] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    refresh_tokens: Mapped[list["RefreshTokenModel"]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    comment_reactions: Mapped[list["CommentReactionModel"]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    movie_reactions: Mapped[list["MovieReactionModel"]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    movie_rates: Mapped[list["MovieRateModel"]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    comments: Mapped[list["CommentModel"]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    favorite_movies: Mapped[list["MovieModel"]] = relationship(
        back_populates="users_favorite",
        lazy="raise",
        secondary="movies_user_favorites",
        passive_deletes=True,
    )

    @property
    def password(self) -> None:
        raise AttributeError("Password is not a readable attribute")

    @password.setter
    def password(self, raw_password: str) -> None:
        validate_password_strength(raw_password)
        hashed_password = hash_password(raw_password)
        self._hashed_password = hashed_password

    def verify_password(self, raw_password: str) -> bool:
        return verify_user_password(raw_password, self._hashed_password)

    @validates("email")
    def validate_email(self, _: str, value: str):
        return validate_email_correctness(raw_email=value)

    def __repr__(self) -> str:
        return (
            f"<UserModel(id={self.id!r}, "
            f"email={self.email!r}, "
            f"is_active={self.is_active!r})>"
        )


class ProfileModel(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    first_name: Mapped[str | None] = mapped_column(VARCHAR(255))
    last_name: Mapped[str | None] = mapped_column(VARCHAR(255))
    avatar: Mapped[str | None] = mapped_column(VARCHAR(255))
    gender: Mapped[GenderEnum | None]
    date_of_birth: Mapped[datetime.date | None]
    info: Mapped[str | None]

    user: Mapped["UserModel"] = relationship(back_populates="profile", lazy="raise")

    def __repr__(self) -> str:
        return f"<ProfileModel(id={self.id!r}, user_id={self.user_id!r})>"


class TokenBaseModel(Base):
    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True))


class ActivationTokenModel(TokenBaseModel):
    __tablename__ = "activation_tokens"

    token: Mapped[str] = mapped_column(
        VARCHAR(255), unique=True, index=True, default=lambda: secrets.token_urlsafe(64)
    )

    user: Mapped["UserModel"] = relationship(
        back_populates="activation_token", lazy="raise"
    )

    def __repr__(self) -> str:
        return (
            f"<ActivationTokenModel(id={self.id!r}, "
            f"user_id={self.user_id!r}, "
            f"expires_at={self.expires_at!r})>"
        )


class ResetTokenModel(TokenBaseModel):
    __tablename__ = "reset_password_tokens"

    token: Mapped[str] = mapped_column(
        VARCHAR(255), unique=True, index=True, default=lambda: secrets.token_urlsafe(64)
    )

    user: Mapped["UserModel"] = relationship(
        back_populates="password_reset_token", lazy="raise"
    )

    def __repr__(self) -> str:
        return (
            f"<ResetTokenModel(id={self.id!r}, "
            f"user_id={self.user_id!r}, "
            f"expires_at={self.expires_at!r})>"
        )


class RefreshTokenModel(TokenBaseModel):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    jti: Mapped[str] = mapped_column(Uuid(as_uuid=False), unique=True, index=True)

    user: Mapped["UserModel"] = relationship(
        back_populates="refresh_tokens", lazy="raise"
    )

    def __repr__(self) -> str:
        return (
            f"<RefreshTokenModel(id={self.id!r}, "
            f"user_id={self.user_id!r}, "
            f"expires_at={self.expires_at!r})>"
        )
