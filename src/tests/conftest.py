from typing import AsyncGenerator, Callable, Any, Awaitable, AsyncIterator
from unittest.mock import AsyncMock

import pytest_asyncio
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from sqlalchemy import text, select
from sqlalchemy.ext.asyncio import AsyncSession as AsyncSessionType

from config.dependencies import (
    get_email_sender,
)
from config.settings import settings
from database.enums.accounts import UserGroupEnum
from database.models.accounts import GroupModel, UserModel
from database.models.base import Base
from database.models.movies import (
    GenreModel,
    StarModel,
    DirectorModel,
    CertificationModel,
    MovieModel,
)
from database.session import AsyncSession
from main import app
from tests.test_data import ACCOUNTS_URL


@pytest_asyncio.fixture
async def clean_mongo():
    yield

    async with AsyncMongoClient(settings.mongo_database_url) as client:
        db = client[settings.MONGO_INITDB_DATABASE]

        for collection in await db.list_collection_names():
            await db[collection].delete_many({})


@pytest_asyncio.fixture(autouse=True)
async def clean_postgres(test_session):
    yield

    await test_session.rollback()

    table_names = [table.name for table in Base.metadata.sorted_tables]
    if not table_names:
        return

    tables_str = ", ".join(f'"{name}"' for name in table_names)
    await test_session.execute(
        text(f"TRUNCATE TABLE {tables_str} RESTART IDENTITY CASCADE;")
    )
    await test_session.commit()


@pytest_asyncio.fixture
async def test_app() -> AsyncIterator[FastAPI]:
    async with LifespanManager(app) as manager:
        yield manager.app


@pytest_asyncio.fixture
async def test_client(test_app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest_asyncio.fixture
async def test_mongo_db(clean_mongo: None) -> AsyncIterator[AsyncDatabase]:
    async with AsyncMongoClient(settings.mongo_database_url) as client:
        db = client[settings.MONGO_INITDB_DATABASE]
        yield db


@pytest_asyncio.fixture
async def test_session() -> AsyncGenerator[AsyncSessionType, None]:
    async with AsyncSession() as session:
        yield session


@pytest_asyncio.fixture
async def email_sender_mock() -> AsyncGenerator[AsyncMock, None]:
    mock = AsyncMock()
    app.dependency_overrides[get_email_sender] = lambda: mock
    yield mock
    app.dependency_overrides.pop(get_email_sender, None)


@pytest_asyncio.fixture
async def create_test_user(
    test_session: AsyncSessionType,
) -> Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]:
    async def test_user(
        data: dict, group_name: UserGroupEnum = UserGroupEnum.USER
    ) -> UserModel:
        group = await test_session.scalar(
            select(GroupModel).where(GroupModel.name == group_name)
        )
        assert group is not None

        user = UserModel(
            **data,
            group=group,
        )
        test_session.add(user)
        await test_session.commit()
        await test_session.refresh(user)

        return user

    return test_user


@pytest_asyncio.fixture
async def test_login(
    test_client: AsyncClient,
) -> Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]:
    async def auth_tokens(auth_data: dict) -> dict:
        response = await test_client.post(ACCOUNTS_URL + "/login/", json=auth_data)

        return response.json()

    return auth_tokens


@pytest_asyncio.fixture
async def create_test_genre(
    test_session,
) -> Callable:
    async def test_genre(data: dict) -> GenreModel:
        genre = GenreModel(**data)
        test_session.add(genre)
        await test_session.commit()

        return genre

    return test_genre


@pytest_asyncio.fixture
async def create_test_actor(
    test_session,
) -> Callable:
    async def test_actor(data: dict) -> StarModel:
        actor = StarModel(**data)
        test_session.add(actor)
        await test_session.commit()

        return actor

    return test_actor


@pytest_asyncio.fixture
async def create_test_director(
    test_session,
) -> Callable:
    async def test_director(data: dict) -> DirectorModel:
        director = DirectorModel(**data)
        test_session.add(director)
        await test_session.commit()

        return director

    return test_director


@pytest_asyncio.fixture
async def create_test_certification(
    test_session,
) -> Callable:
    async def test_certification(data: dict) -> CertificationModel:
        certification = CertificationModel(**data)
        test_session.add(certification)
        await test_session.commit()

        return certification

    return test_certification


@pytest_asyncio.fixture
async def create_test_movie(
    test_session,
) -> Callable:
    async def test_movie(data: dict) -> MovieModel:
        movie = MovieModel(**data)
        test_session.add(movie)
        await test_session.commit()

        return movie

    return test_movie
