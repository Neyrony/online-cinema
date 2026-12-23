import secrets
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums.accounts import UserGroupEnum
from database.models.accounts import UserModel, ActivationTokenModel, GroupModel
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


async def test_activate_account_success(
    test_session: AsyncSession, test_client: AsyncClient, email_sender_mock: AsyncMock
) -> None:
    register_response = await test_client.post(
        ACCOUNTS_URL + "/register/", json=AUTH_DATA
    )

    access_token = await test_session.scalar(
        select(ActivationTokenModel).where(
            ActivationTokenModel.user_id == register_response.json()["id"]
        )
    )
    assert access_token is not None

    activate_response = await test_client.post(
        ACCOUNTS_URL + "/activate/", json={"token": access_token.token}
    )

    assert activate_response.status_code == 200

    user = await test_session.get(UserModel, register_response.json()["id"])
    assert user is not None
    assert user.is_active

    access_token = await test_session.scalar(
        select(ActivationTokenModel).where(
            ActivationTokenModel.user_id == register_response.json()["id"]
        )
    )
    assert access_token is None

    email_sender_mock.send_activation_email_completed.assert_called_once()


async def test_activate_account_expired_token(
    test_session: AsyncSession, test_client: AsyncClient
) -> None:
    group = await test_session.scalar(
        select(GroupModel).where(GroupModel.name == UserGroupEnum.USER)
    )

    assert group is not None

    user = UserModel(
        **AUTH_DATA,
        group=group,
    )
    test_session.add(user)
    await test_session.commit()

    expired_token = ActivationTokenModel(
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1), user_id=user.id
    )
    test_session.add(expired_token)
    await test_session.commit()

    test_session.add(expired_token)

    response = await test_client.post(
        ACCOUNTS_URL + "/activate/", json={"token": expired_token.token}
    )

    assert response.status_code == 410


async def test_activate_account_already_active(
    test_session: AsyncSession, test_client: AsyncClient
):
    register_response = await test_client.post(
        ACCOUNTS_URL + "/register/", json=AUTH_DATA
    )

    user = await test_session.get(UserModel, register_response.json()["id"])

    user.is_active = True
    await test_session.commit()

    access_token = await test_session.scalar(
        select(ActivationTokenModel).where(
            ActivationTokenModel.user_id == register_response.json()["id"]
        )
    )
    assert access_token is not None

    activate_response = await test_client.post(
        ACCOUNTS_URL + "/activate/", json={"token": access_token.token}
    )

    assert activate_response.status_code == 409


async def test_activate_account_without_token(
    test_session: AsyncSession, test_client: AsyncClient
) -> None:
    response = await test_client.post(
        ACCOUNTS_URL + "/activate/", json={"token": secrets.token_urlsafe(64)}
    )

    assert response.status_code == 400
