import secrets
from datetime import datetime, timezone, timedelta
from typing import Callable
from unittest.mock import AsyncMock

import jwt
from httpx import AsyncClient
from sqlalchemy import select, exists, func
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from database.enums.accounts import UserGroupEnum
from database.models.accounts import (
    UserModel,
    ActivationTokenModel,
    RefreshTokenModel,
    ResetTokenModel,
    ProfileModel,
    GroupModel,
)
from security.jwt_manager import jwt_manager
from tests.conftest import test_client
from tests.test_data import (
    ACCOUNTS_URL,
    AUTH_DATA_NOT_ACTIVE_USER,
    AUTH_DATA_ACTIVE_USER,
    PROFILE_DATA,
)


async def test_register_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    email_sender_mock: AsyncMock,
) -> None:
    response = await test_client.post(
        ACCOUNTS_URL + "/register/", json=AUTH_DATA_NOT_ACTIVE_USER
    )

    assert response.status_code == 201

    user = await test_session.scalar(
        select(UserModel).where(UserModel.email == AUTH_DATA_NOT_ACTIVE_USER["email"])
    )

    assert user is not None
    assert user.email == AUTH_DATA_NOT_ACTIVE_USER["email"]
    assert user.verify_password(AUTH_DATA_NOT_ACTIVE_USER["password"])

    activate_token = await test_session.scalar(
        select(ActivationTokenModel).where(ActivationTokenModel.user_id == user.id)
    )

    email_sender_mock.send_activation_email_request.assert_called_once()

    assert activate_token is not None


async def test_register_duplicate_email(test_client: AsyncClient) -> None:
    await test_client.post(ACCOUNTS_URL + "/register/", json=AUTH_DATA_NOT_ACTIVE_USER)
    response = await test_client.post(
        ACCOUNTS_URL + "/register/", json=AUTH_DATA_NOT_ACTIVE_USER
    )

    assert response.status_code == 409


async def test_activate_account_success(
    test_session: AsyncSession, test_client: AsyncClient, email_sender_mock: AsyncMock
) -> None:
    register_response = await test_client.post(
        ACCOUNTS_URL + "/register/", json=AUTH_DATA_NOT_ACTIVE_USER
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
    test_session: AsyncSession, test_client: AsyncClient, create_test_user: Callable
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_NOT_ACTIVE_USER, group_name=UserGroupEnum.USER
    )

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
        ACCOUNTS_URL + "/register/", json=AUTH_DATA_NOT_ACTIVE_USER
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


async def test_resend_activation_email_success(
    test_session: AsyncSession, test_client: AsyncClient, email_sender_mock: AsyncMock
) -> None:
    register_response = await test_client.post(
        ACCOUNTS_URL + "/register/", json=AUTH_DATA_NOT_ACTIVE_USER
    )

    old_activation_token = await test_session.scalar(
        select(ActivationTokenModel).where(
            ActivationTokenModel.user_id == register_response.json()["id"]
        )
    )

    await test_client.post(
        ACCOUNTS_URL + "/resend-activation/",
        json={"email": register_response.json()["email"]},
    )

    new_activation_token = await test_session.scalar(
        select(ActivationTokenModel).where(
            ActivationTokenModel.user_id == register_response.json()["id"]
        )
    )

    assert old_activation_token.token != new_activation_token.token

    assert email_sender_mock.send_activation_email_request.call_count == 2


async def test_resend_activation_user_active(
    test_session: AsyncSession,
    test_client: AsyncClient,
    email_sender_mock: AsyncMock,
    create_test_user: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER,
        group_name=UserGroupEnum.USER,
    )

    response = await test_client.post(
        ACCOUNTS_URL + "/resend-activation/",
        json={"email": user.email},
    )

    assert response.status_code == 200
    email_sender_mock.send_activation_email_request.assert_not_called()


async def test_resend_activation_user_do_not_exist(
    test_session: AsyncSession,
    test_client: AsyncClient,
    email_sender_mock: AsyncMock,
):
    response = await test_client.post(
        ACCOUNTS_URL + "/resend-activation/",
        json={"email": "notexist@gmail.com"},
    )

    assert response.status_code == 200
    email_sender_mock.send_activation_email_request.assert_not_called()


async def test_login_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
) -> None:
    await create_test_user(
        data=AUTH_DATA_ACTIVE_USER,
        group_name=UserGroupEnum.USER,
    )

    response = await test_client.post(
        ACCOUNTS_URL + "/login/", json=AUTH_DATA_ACTIVE_USER
    )

    assert response.status_code == 200

    access_token = response.json()["access_token"]
    refresh_token = response.json()["refresh_token"]

    assert jwt_manager.decode_access_token(access_token) == jwt.decode(
        access_token,
        settings.JWT_ACCESS_SECRET_KEY,
        algorithms=["HS256"],
    )

    encoded_refresh_token = jwt_manager.decode_refresh_token(refresh_token)

    assert encoded_refresh_token == jwt.decode(
        refresh_token,
        settings.JWT_REFRESH_SECRET_KEY,
        algorithms=["HS256"],
    )

    assert await test_session.scalar(
        select(exists().where(RefreshTokenModel.jti == encoded_refresh_token["jti"]))
    )


async def test_login_auth_problem(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
) -> None:
    await create_test_user(
        data=AUTH_DATA_NOT_ACTIVE_USER, group_name=UserGroupEnum.USER
    )

    response = await test_client.post(
        ACCOUNTS_URL + "/login/",
        json=AUTH_DATA_NOT_ACTIVE_USER | {"email": "incorrect@email.com"},
    )

    assert response.status_code == 401

    response = await test_client.post(
        ACCOUNTS_URL + "/login/",
        json=AUTH_DATA_NOT_ACTIVE_USER | {"password": "Incorrect12345!"},
    )

    assert response.status_code == 401


async def test_login_user_not_active(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
) -> None:
    await create_test_user(
        data=AUTH_DATA_NOT_ACTIVE_USER, group_name=UserGroupEnum.USER
    )

    response = await test_client.post(
        ACCOUNTS_URL + "/login/", json=AUTH_DATA_NOT_ACTIVE_USER
    )

    assert response.status_code == 403


async def test_logout_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(
        data=AUTH_DATA_ACTIVE_USER,
        group_name=UserGroupEnum.USER,
    )

    login_response = await test_login(auth_data=AUTH_DATA_ACTIVE_USER)
    access_token = login_response["access_token"]
    refresh_token = login_response["refresh_token"]

    decoded_refresh_token = jwt.decode(
        refresh_token,
        settings.JWT_REFRESH_SECRET_KEY,
        algorithms=["HS256"],
    )

    logout_response = await test_client.post(
        ACCOUNTS_URL + "/logout/",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"refresh_token": refresh_token},
    )

    assert logout_response.status_code == 200
    assert not await test_session.scalar(
        select(exists().where(RefreshTokenModel.jti == decoded_refresh_token["jti"]))
    )


async def test_logout_incorrect_refresh_token(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
):
    await create_test_user(
        data=AUTH_DATA_ACTIVE_USER,
        group_name=UserGroupEnum.USER,
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    logout_response = await test_client.post(
        ACCOUNTS_URL + "/logout/",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"refresh_token": "incorrect_refresh_token"},
    )

    assert logout_response.status_code == 401


async def test_logout_all_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    await test_login(auth_data=AUTH_DATA_ACTIVE_USER)
    login_response = await test_login(auth_data=AUTH_DATA_ACTIVE_USER)
    access_token = login_response["access_token"]

    logout_all_response = await test_client.post(
        ACCOUNTS_URL + "/logout-all/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert logout_all_response.status_code == 200

    refresh_tokens = (
        await test_session.scalars(
            select(RefreshTokenModel).where(RefreshTokenModel.user_id == user.id)
        )
    ).all()

    assert len(refresh_tokens) == 0


async def test_token_refresh_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
):
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    refresh_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["refresh_token"]

    response = await test_client.post(
        ACCOUNTS_URL + "/token/refresh/",
        json={"refresh_token": refresh_token},
    )

    assert response.status_code == 200

    new_refresh_token = (
        await test_session.scalars(
            select(RefreshTokenModel).where(RefreshTokenModel.user_id == user.id)
        )
    ).one_or_none()

    assert new_refresh_token is not None
    assert (
        new_refresh_token.jti
        != jwt.decode(
            refresh_token,
            settings.JWT_REFRESH_SECRET_KEY,
            algorithms=["HS256"],
        )["jti"]
    )
    assert (
        jwt.decode(
            response.json()["access_token"],
            settings.JWT_ACCESS_SECRET_KEY,
            algorithms=["HS256"],
        )["sub"]
        == user.email
    )


async def test_token_refresh_incorrect_refresh_token(
    test_client: AsyncClient,
):
    response = await test_client.post(
        ACCOUNTS_URL + "/token/refresh/",
        json={"refresh_token": "invalid_refresh_token"},
    )
    assert response.status_code == 401


async def test_password_reset_request_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )

    old_reset_token = ResetTokenModel(
        user_id=user.id, expires_at=datetime.now(timezone.utc)
    )

    test_session.add(old_reset_token)
    await test_session.commit()

    response = await test_client.post(
        ACCOUNTS_URL + "/password-reset/request/", json={"email": user.email}
    )

    assert response.status_code == 200

    new_reset_token = await test_session.scalar(
        select(ResetTokenModel).where(ResetTokenModel.user_id == user.id)
    )

    assert new_reset_token is not None
    assert old_reset_token.token != new_reset_token.token
    assert (
        await test_session.scalar(
            select(func.count(ResetTokenModel.id)).where(
                ResetTokenModel.user_id == user.id
            )
        )
        == 1
    )

    email_sender_mock.send_password_reset_request.assert_called_once()


async def test_password_reset_request_inactive_user(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_NOT_ACTIVE_USER, group_name=UserGroupEnum.USER
    )

    old_reset_token = ResetTokenModel(
        user_id=user.id, expires_at=datetime.now(timezone.utc)
    )

    test_session.add(old_reset_token)
    await test_session.commit()

    response = await test_client.post(
        ACCOUNTS_URL + "/password-reset/request/", json={"email": user.email}
    )

    assert response.status_code == 200

    new_reset_token = await test_session.scalar(
        select(ResetTokenModel).where(ResetTokenModel.user_id == user.id)
    )

    assert new_reset_token is not None
    assert old_reset_token.token == new_reset_token.token
    assert (
        await test_session.scalar(
            select(func.count(ResetTokenModel.id)).where(
                ResetTokenModel.user_id == user.id
            )
        )
        == 1
    )

    email_sender_mock.send_password_reset_request.assert_not_called()


async def test_password_reset_request_user_do_not_exist(
    test_session: AsyncSession,
    test_client: AsyncClient,
    email_sender_mock: AsyncMock,
) -> None:
    response = await test_client.post(
        ACCOUNTS_URL + "/password-reset/request/", json={"email": "incorrect@gmail.com"}
    )

    assert response.status_code == 200

    assert await test_session.scalar(select(func.count(ResetTokenModel.id))) == 0

    email_sender_mock.send_password_reset_request.assert_not_called()


async def test_password_reset_complete_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    await test_login(auth_data=AUTH_DATA_ACTIVE_USER)
    await test_login(auth_data=AUTH_DATA_ACTIVE_USER)

    reset_token = ResetTokenModel(
        user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(days=1)
    )

    test_session.add(reset_token)
    await test_session.commit()

    new_password = AUTH_DATA_ACTIVE_USER["password"] + "67890"

    response = await test_client.post(
        ACCOUNTS_URL + "/password-reset/complete/",
        json={"token": reset_token.token, "new_password": new_password},
    )

    assert response.status_code == 200

    await test_session.refresh(user)
    assert user.verify_password(new_password)

    assert await test_session.scalar(select(func.count(ResetTokenModel.id))) == 0
    assert (
        await test_session.scalar(
            select(func.count(RefreshTokenModel.id)).where(
                RefreshTokenModel.user_id == user.id
            )
        )
        == 0
    )

    email_sender_mock.send_password_reset_completed.assert_called_once()


async def test_password_reset_complete_expired_token(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    await test_login(auth_data=AUTH_DATA_ACTIVE_USER)
    await test_login(auth_data=AUTH_DATA_ACTIVE_USER)

    reset_token = ResetTokenModel(
        user_id=user.id, expires_at=datetime.now(timezone.utc) - timedelta(days=1)
    )

    test_session.add(reset_token)
    await test_session.commit()

    new_password = AUTH_DATA_ACTIVE_USER["password"] + "67890"

    response = await test_client.post(
        ACCOUNTS_URL + "/password-reset/complete/",
        json={"token": reset_token.token, "new_password": new_password},
    )

    assert response.status_code == 400

    await test_session.refresh(user)
    assert not user.verify_password(new_password)

    assert await test_session.scalar(select(func.count(ResetTokenModel.id))) == 1
    assert (
        await test_session.scalar(
            select(func.count(RefreshTokenModel.id)).where(
                RefreshTokenModel.user_id == user.id
            )
        )
        == 2
    )

    email_sender_mock.send_password_reset_completed.assert_not_called()


async def test_password_reset_complete_not_active_user(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_NOT_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    reset_token = ResetTokenModel(
        user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(days=1)
    )

    test_session.add(reset_token)
    await test_session.commit()

    new_password = AUTH_DATA_NOT_ACTIVE_USER["password"] + "67890"

    response = await test_client.post(
        ACCOUNTS_URL + "/password-reset/complete/",
        json={"token": reset_token.token, "new_password": new_password},
    )

    assert response.status_code == 403

    await test_session.refresh(user)
    assert not user.verify_password(new_password)

    assert await test_session.scalar(select(func.count(ResetTokenModel.id))) == 1

    email_sender_mock.send_password_reset_completed.assert_not_called()


async def test_password_reset_complete_invalid_token(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    new_password = AUTH_DATA_NOT_ACTIVE_USER["password"] + "67890"

    response = await test_client.post(
        ACCOUNTS_URL + "/password-reset/complete/",
        json={"token": "invalid_token", "new_password": new_password},
    )

    assert response.status_code == 400

    email_sender_mock.send_password_reset_completed.assert_not_called()


async def test_change_password_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    new_password = AUTH_DATA_ACTIVE_USER["password"] + "67890"

    response = await test_client.post(
        ACCOUNTS_URL + "/change-password/",
        json={
            "old_password": AUTH_DATA_ACTIVE_USER["password"],
            "new_password": new_password,
        },
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    await test_session.refresh(user)

    assert user.verify_password(new_password)
    assert (
        await test_session.scalar(
            select(func.count(RefreshTokenModel.id)).where(
                RefreshTokenModel.user_id == user.id
            )
        )
        == 0
    )


async def test_change_password_same_password(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.post(
        ACCOUNTS_URL + "/change-password/",
        json={
            "old_password": AUTH_DATA_ACTIVE_USER["password"],
            "new_password": AUTH_DATA_ACTIVE_USER["password"],
        },
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 400

    assert (
        await test_session.scalar(
            select(func.count(RefreshTokenModel.id)).where(
                RefreshTokenModel.user_id == user.id
            )
        )
        == 1
    )


async def test_change_password_incorrect_new_password(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    new_password = AUTH_DATA_ACTIVE_USER["password"] + "67890"

    response = await test_client.post(
        ACCOUNTS_URL + "/change-password/",
        json={
            "old_password": "incorrect_new_password",
            "new_password": new_password,
        },
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 400

    await test_session.refresh(user)

    assert not user.verify_password(new_password)

    assert (
        await test_session.scalar(
            select(func.count(RefreshTokenModel.id)).where(
                RefreshTokenModel.user_id == user.id
            )
        )
        == 1
    )


async def test_me_success(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        ACCOUNTS_URL + "/me/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    response_data = response.json()
    assert response_data["id"] == user.id
    assert response_data["email"] == user.email
    assert datetime.fromisoformat(response_data["created_at"]) == user.created_at
    assert "password" not in response_data


async def test_me_profile_get(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        ACCOUNTS_URL + "/me/profile/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    profile = await test_session.scalar(
        select(ProfileModel).where(ProfileModel.id == user.id)
    )
    assert profile is not None

    response_data = response.json()
    assert response_data["id"] == profile.id
    assert response_data["first_name"] == profile.first_name
    assert response_data["last_name"] == profile.last_name
    assert response_data["avatar"] == profile.avatar
    assert response_data["gender"] == profile.gender
    assert response_data["date_of_birth"] == profile.date_of_birth
    assert response_data["info"] == profile.info


async def test_me_profile_patch_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(
        data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.patch(
        ACCOUNTS_URL + "/me/profile/",
        data=PROFILE_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    profile = await test_session.scalar(
        select(ProfileModel).where(ProfileModel.id == user.id)
    )
    assert profile is not None

    assert PROFILE_DATA["first_name"] == profile.first_name
    assert PROFILE_DATA["last_name"] == profile.last_name
    assert PROFILE_DATA["gender"] == profile.gender
    assert PROFILE_DATA["date_of_birth"] == profile.date_of_birth.isoformat()
    assert PROFILE_DATA["info"] == profile.info


async def test_admin_user(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    user2_group = UserGroupEnum.USER
    user2 = await create_test_user(
        AUTH_DATA_NOT_ACTIVE_USER,
        group_name=user2_group,
    )

    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        ACCOUNTS_URL + "/admin/users/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data["users"]) == 2
    assert response_data["users"][1]["id"] == user2.id
    assert response_data["users"][1]["group"] == user2_group
    assert response_data["users"][1]["email"] == user2.email
    assert response_data["users"][1]["is_active"] == user2.is_active
    assert (
        datetime.fromisoformat(response_data["users"][1]["created_at"])
        == user2.created_at
    )
    assert (
        datetime.fromisoformat(response_data["users"][1]["updated_at"])
        == user2.updated_at
    )


async def test_admin_users_group_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    user2 = await create_test_user(
        AUTH_DATA_NOT_ACTIVE_USER,
        group_name=UserGroupEnum.USER,
    )

    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    new_group = UserGroupEnum.MODERATOR

    response = await test_client.patch(
        ACCOUNTS_URL + f"/admin/users/{user2.id}/group/",
        json={"group": new_group},
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    group_id = await test_session.scalar(
        select(GroupModel.id).where(GroupModel.name == new_group)
    )
    await test_session.refresh(user2)

    assert user2.group_id == group_id


async def test_admin_users_group_change_to_yourself(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    user = await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    new_group = UserGroupEnum.MODERATOR

    response = await test_client.patch(
        ACCOUNTS_URL + f"/admin/users/{user.id}/group/",
        json={"group": new_group},
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 403

    group_id = await test_session.scalar(
        select(GroupModel.id).where(GroupModel.name == new_group)
    )
    await test_session.refresh(user)

    assert user.group_id != group_id


async def test_admin_users_group_user_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    new_group = UserGroupEnum.MODERATOR

    response = await test_client.patch(
        ACCOUNTS_URL + f"/admin/users/999/group/",
        json={"group": new_group},
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_admin_users_group_group_not_exist(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    new_group = "not_existing_group"

    response = await test_client.patch(
        ACCOUNTS_URL + f"/admin/users/999/group/",
        json={"group": new_group},
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 422


async def test_activate_user_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    user2 = await create_test_user(
        AUTH_DATA_NOT_ACTIVE_USER,
        group_name=UserGroupEnum.USER,
    )
    activation_token = ActivationTokenModel(
        user_id=user2.id, expires_at=datetime.now(timezone.utc) + timedelta(days=1)
    )

    test_session.add(activation_token)
    await test_session.commit()

    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.patch(
        ACCOUNTS_URL + f"/admin/users/{user2.id}/activate/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    await test_session.refresh(user2)
    assert user2.is_active
    assert not await test_session.scalar(
        select(exists().where(ActivationTokenModel.user_id == user2.id))
    )
    email_sender_mock.send_activation_email_completed.assert_called_once()


async def test_activate_user_already_active(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    user2 = await create_test_user(
        AUTH_DATA_ACTIVE_USER | {"email": "user2@gmail.com"},
        group_name=UserGroupEnum.USER,
    )
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.patch(
        ACCOUNTS_URL + f"/admin/users/{user2.id}/activate/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409
    email_sender_mock.send_activation_email_completed.assert_not_called()


async def test_activate_user_not_exist(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    email_sender_mock: AsyncMock,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.ADMIN)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.patch(
        ACCOUNTS_URL + "/admin/users/999/activate/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404
    email_sender_mock.send_activation_email_completed.assert_not_called()
