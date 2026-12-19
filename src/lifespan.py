from contextlib import asynccontextmanager

from fastapi import FastAPI

from crud.accounts.users import get_or_create_user_group
from database.enums.accounts import UserGroupEnum
from database.session import AsyncSession


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncSession() as session:
        for group in UserGroupEnum:
            await get_or_create_user_group(session, group)
        await session.commit()

    yield
