from sqlalchemy.ext.asyncio import AsyncSession

from database.models.accounts import ActivationTokenModel


async def create_activate_token(db: AsyncSession, user_id: int):
    activation_token = ActivationTokenModel(user_id=user_id)

    db.add(activation_token)
    await db.flush()

    return activation_token
