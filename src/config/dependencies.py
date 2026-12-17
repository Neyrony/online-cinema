from typing import Annotated, AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import Settings as CinemaSettings, settings
from database.session import AsyncSession as AsyncSessionFactory


def get_settings() -> CinemaSettings:
    return settings


Settings = Annotated[CinemaSettings, Depends(get_settings)]


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionFactory() as db:
        yield db


DBDep = Annotated[AsyncSession, Depends(get_db)]
