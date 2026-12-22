import pytest_asyncio
from pymongo import AsyncMongoClient

from config.settings import settings


@pytest_asyncio.fixture
async def clean_mongo():
    yield

    async with AsyncMongoClient(settings.MONGO_URI) as client:
        db = client[settings.MONGO_DATABASE]

        for collection in await db.list_collection_names():
            await db[collection].delete_many({})
