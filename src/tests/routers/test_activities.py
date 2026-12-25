from datetime import datetime, timezone
from typing import Callable

import jwt
import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from httpx_ws import aconnect_ws, WebSocketDisconnect
from httpx_ws.transport import ASGIWebSocketTransport
from pymongo.asynchronous.database import AsyncDatabase

from config.settings import settings
from database.enums.accounts import UserGroupEnum, ActivitiesEnum
from tests.test_data import AUTH_DATA_ACTIVE_USER, ACTIVITIES_URL


async def test_activity_websocket_success(
    test_app: FastAPI,
    create_test_user: Callable,
    test_login: Callable,
    test_mongo_db: AsyncDatabase,
) -> None:
    async with AsyncClient(
        transport=ASGIWebSocketTransport(app=test_app), base_url="http://test"
    ) as test_client:
        user1 = await create_test_user(
            AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN
        )
        user2 = await create_test_user(
            AUTH_DATA_ACTIVE_USER | {"email": "user2@test.com"},
            group_name=UserGroupEnum.USER,
        )
        access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))[
            "access_token"
        ]

        user2_connected_at = datetime.now(timezone.utc)

        await test_mongo_db["activity"].insert_one(
            {
                "email": user2.email,
                "status": ActivitiesEnum.ONLINE,
                "connected_at": user2_connected_at,
                "disconnected_at": None,
            }
        )

        async with aconnect_ws(ACTIVITIES_URL + "/ws/activity/", test_client) as ws:
            await ws.send_json({"token": access_token})
            data = await ws.receive_json()
            assert data["event"] == "online_users"
            assert data["users"][0]["email"] == user2.email
            assert data["users"][0]["status"] == ActivitiesEnum.ONLINE
            assert (
                abs(
                    (
                        datetime.fromisoformat(
                            data["users"][0]["connected_at"]
                        ).replace(tzinfo=timezone.utc)
                        - user2_connected_at
                    ).total_seconds()
                )
                < 0.01
            )
            assert data["users"][0]["disconnected_at"] is None

        user1_data = await test_mongo_db["activity"].find_one({"email": user1.email})

        assert user1_data is not None
        assert user1_data["status"] == ActivitiesEnum.OFFLINE
        assert user1_data["connected_at"] is not None
        assert user1_data["disconnected_at"] is not None


async def test_activity_websocket_auth_incorrect_type(
    test_app: FastAPI,
    create_test_user: Callable,
    test_login: Callable,
    test_mongo_db: AsyncDatabase,
) -> None:
    async with AsyncClient(
        transport=ASGIWebSocketTransport(app=test_app), base_url="http://test"
    ) as test_client:
        user = await create_test_user(
            AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN
        )
        access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))[
            "access_token"
        ]

        async with aconnect_ws(ACTIVITIES_URL + "/ws/activity/", test_client) as ws:
            await ws.send_json(access_token)
            with pytest.raises(WebSocketDisconnect) as exc_info:
                await ws.receive_json()

    assert not await test_mongo_db["activity"].find_one({"email": user.email})
    assert exc_info.value.code == 1003


async def test_activity_websocket_invalid_token(
    test_app: FastAPI,
    create_test_user: Callable,
    test_login: Callable,
    test_mongo_db: AsyncDatabase,
) -> None:
    async with AsyncClient(
        transport=ASGIWebSocketTransport(app=test_app), base_url="http://test"
    ) as test_client:
        access_token = jwt.encode({}, settings.JWT_ACCESS_SECRET_KEY, algorithm="HS256")

        async with aconnect_ws(ACTIVITIES_URL + "/ws/activity/", test_client) as ws:
            await ws.send_json({"token": access_token})
            with pytest.raises(WebSocketDisconnect) as exc_info:
                await ws.receive_json()

    assert exc_info.value.code == 1008
