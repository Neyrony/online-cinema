from datetime import datetime, timezone, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from database.models.accounts import ActivationTokenModel


async def create_activate_token(db: AsyncSession, user_id: int):
    activation_token = ActivationTokenModel(
        user_id=user_id,
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.ACTIVATION_TOKEN_EXPIRE_DAYS),
    )

    db.add(activation_token)
    await db.flush()

    return activation_token
