from datetime import datetime, timezone, timedelta

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from database.models.accounts import (
    ActivationTokenModel,
    RefreshTokenModel,
    ResetTokenModel,
)


async def create_activate_token(db: AsyncSession, user_id: int):
    activation_token = ActivationTokenModel(
        user_id=user_id,
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.ACTIVATION_TOKEN_EXPIRE_DAYS),
    )

    db.add(activation_token)
    await db.flush()

    return activation_token


async def get_activation_token_by_value(
    db: AsyncSession, token_value: str
) -> ActivationTokenModel | None:
    return await db.scalar(
        select(ActivationTokenModel).where(ActivationTokenModel.token == token_value)
    )


async def get_activation_token_by_user(
    db: AsyncSession, user_id: int
) -> ActivationTokenModel | None:
    return await db.scalar(
        select(ActivationTokenModel).where(ActivationTokenModel.user_id == user_id)
    )


async def delete_activation_token(
    db: AsyncSession, token: ActivationTokenModel
) -> None:
    await db.delete(token)
    await db.flush()


async def create_refresh_token(
    db: AsyncSession, jti: str, user_id: int, expires_at: datetime
):
    refresh_token = RefreshTokenModel(jti=jti, user_id=user_id, expires_at=expires_at)

    db.add(refresh_token)
    await db.flush()

    return refresh_token


async def get_refresh_token_by_jti(
    db: AsyncSession, jti: str
) -> RefreshTokenModel | None:
    return await db.scalar(
        select(RefreshTokenModel).where(RefreshTokenModel.jti == jti)
    )


async def delete_refresh_token(
    db: AsyncSession, refresh_token: RefreshTokenModel
) -> None:
    await db.delete(refresh_token)
    await db.flush()


async def delete_all_user_refresh_tokens(db: AsyncSession, user_id: int) -> None:
    await db.execute(
        delete(RefreshTokenModel).where(RefreshTokenModel.user_id == user_id)
    )


async def create_reset_token(db: AsyncSession, user_id: int) -> ResetTokenModel:
    reset_token = ResetTokenModel(
        user_id=user_id,
        expires_at=datetime.now(timezone.utc)
        + timedelta(minutes=settings.RESET_PASSWORD_TOKEN_EXPIRE_MINUTES),
    )

    db.add(reset_token)
    await db.flush()

    return reset_token


async def get_reset_token_by_user_id(
    db: AsyncSession, user_id: int
) -> ResetTokenModel | None:
    return await db.scalar(
        select(ResetTokenModel).where(ResetTokenModel.user_id == user_id)
    )


async def get_reset_token_by_token_name(
    db: AsyncSession, token: str
) -> ResetTokenModel | None:
    return await db.scalar(
        select(ResetTokenModel).where(ResetTokenModel.token == token)
    )


async def delete_reset_token(db: AsyncSession, reset_token: ResetTokenModel) -> None:
    await db.delete(reset_token)
    await db.flush()


async def delete_expired_tokens(db: AsyncSession):
    date = datetime.now(timezone.utc)
    await db.execute(
        delete(ActivationTokenModel).where(ActivationTokenModel.expires_at < date)
    )
    await db.execute(
        delete(RefreshTokenModel).where(RefreshTokenModel.expires_at < date)
    )
    await db.execute(delete(ResetTokenModel).where(ResetTokenModel.expires_at < date))

    await db.flush()
