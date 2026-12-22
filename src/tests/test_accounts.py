from unittest.mock import AsyncMock

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.accounts import UserModel, ActivationTokenModel
from main import api_version_prefix

AUTH_DATA = {"email": "user@test.com", "password": "Test12345!"}
ACCOUNTS_URL = f"{api_version_prefix}/accounts"


async def test_register_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    email_sender_mock: AsyncMock,
) -> None:
    response = await test_client.post(ACCOUNTS_URL + "/register/", json=AUTH_DATA)

    assert response.status_code == 201

    user = await test_session.scalar(
        select(UserModel).where(UserModel.email == AUTH_DATA["email"])
    )

    assert user is not None
    assert user.email == AUTH_DATA["email"]
    assert user.verify_password(AUTH_DATA["password"])

    activate_token = await test_session.scalar(
        select(ActivationTokenModel).where(ActivationTokenModel.user_id == user.id)
    )

    email_sender_mock.send_activation_email_request.assert_called_once()

    assert activate_token is not None


async def test_register_duplicate_email(test_client: AsyncClient) -> None:
    await test_client.post(ACCOUNTS_URL + "/register/", json=AUTH_DATA)
    response = await test_client.post(ACCOUNTS_URL + "/register/", json=AUTH_DATA)

    assert response.status_code == 409
