from unittest.mock import AsyncMock

import pytest_asyncio
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from pymongo import AsyncMongoClient
from sqlalchemy import text

from config.dependencies import get_email_sender
from config.settings import settings
from database.models.base import Base
from database.session import AsyncSession
from main import app


@pytest_asyncio.fixture
async def clean_mongo():
    yield

    async with AsyncMongoClient(settings.MONGO_URI) as client:
        db = client[settings.MONGO_DATABASE]

        for collection in await db.list_collection_names():
            await db[collection].delete_many({})


@pytest_asyncio.fixture(autouse=True)
async def clean_postgres():
    yield

    table_names = [table.name for table in Base.metadata.sorted_tables]
    if not table_names:
        return

    tables_str = ", ".join(f'"{name}"' for name in table_names)
    async with AsyncSession() as session:
        await session.execute(
            text(f"TRUNCATE TABLE {tables_str} RESTART IDENTITY CASCADE;")
        )
        await session.commit()


@pytest_asyncio.fixture
async def test_client():
    async with LifespanManager(app) as manager:
        transport = ASGITransport(app=manager.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


@pytest_asyncio.fixture
async def test_session():
    async with AsyncSession() as session:
        yield session


@pytest_asyncio.fixture
async def email_sender_mock():
    mock = AsyncMock()
    app.dependency_overrides[get_email_sender] = lambda: mock
    yield mock
    app.dependency_overrides.clear()
