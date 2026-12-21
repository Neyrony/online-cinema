from contextlib import asynccontextmanager

from fastapi import FastAPI
from pymongo import AsyncMongoClient

from config.settings import settings
from crud.accounts.users import get_or_create_user_group
from database.enums.accounts import UserGroupEnum
from database.indexes import create_mongo_indexes
from database.session import AsyncSession


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncSession() as session:
        for group in UserGroupEnum:
            await get_or_create_user_group(session, group)
        await session.commit()

    async with AsyncMongoClient(settings.mongo_database_url) as client:
        await client.admin.command("ping")

        db = client[settings.MONGO_INITDB_DATABASE]
        app.state.mongo_client = client
        app.state.mongo_db = db

        await create_mongo_indexes(db=db)

        yield
