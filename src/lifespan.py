from contextlib import asynccontextmanager

from fastapi import FastAPI
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from config.settings import settings
from crud.accounts.users import get_or_create_user_group
from database.enums.accounts import UserGroupEnum
from database.indexes import create_mongo_indexes
from database.session import AsyncSession
from security.jwt_manager import jwt_manager
from user_activities.activity_manager import WebSocketActivityManager
from user_activities.activity_repo import UserActivityRepository
from user_activities.activity_service import UserActivityService


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncSession() as session:
        for group in UserGroupEnum:
            await get_or_create_user_group(session, group)
        await session.commit()

    client: AsyncMongoClient
    db: AsyncDatabase
    async with AsyncMongoClient(settings.mongo_database_url) as client:
        await client.admin.command("ping")

        db = client[settings.MONGO_INITDB_DATABASE]
        app.state.mongo_client = client
        app.state.mongo_db = db

        await create_mongo_indexes(db=db)

        websocket_manager = WebSocketActivityManager()
        websocket_repo = UserActivityRepository(mongo_db=db)
        app.state.websocket_manager = websocket_manager
        app.state.websocket_repo = websocket_repo
        app.state.activity_service = UserActivityService(
            repo=websocket_repo, manager=websocket_manager, jwt_manager=jwt_manager
        )

        yield
