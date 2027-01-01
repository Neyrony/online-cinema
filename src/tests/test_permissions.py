from typing import Callable

import pytest
from httpx import AsyncClient

from database.enums.accounts import UserGroupEnum
from tests.test_data import (
    ACCOUNTS_URL,
    AUTH_DATA_ACTIVE_USER,
    GENRES_URL,
    ACTORS_URL,
    DIRECTORS_URL,
    CERTIFICATIONS_URL,
)

USER_ENDPOINTS = [
    ("POST", ACCOUNTS_URL + "/logout/"),
    ("POST", ACCOUNTS_URL + "/logout-all/"),
    ("POST", ACCOUNTS_URL + "/change-password/"),
    ("GET", ACCOUNTS_URL + "/me/"),
    ("GET", ACCOUNTS_URL + "/me/profile/"),
    ("PATCH", ACCOUNTS_URL + "/me/profile/"),
]

MODERATOR_ENDPOINTS = [
    ("POST", GENRES_URL + "/"),
    ("GET", GENRES_URL + "/1/"),
    ("PATCH", GENRES_URL + "/1/"),
    ("DELETE", GENRES_URL + "/1/"),
    ("GET", ACTORS_URL + "/"),
    ("POST", ACTORS_URL + "/"),
    ("GET", ACTORS_URL + "/1/"),
    ("PATCH", ACTORS_URL + "/1/"),
    ("DELETE", ACTORS_URL + "/1/"),
    ("GET", DIRECTORS_URL + "/"),
    ("POST", DIRECTORS_URL + "/"),
    ("GET", DIRECTORS_URL + "/1/"),
    ("PATCH", DIRECTORS_URL + "/1/"),
    ("DELETE", DIRECTORS_URL + "/1/"),
    ("GET", CERTIFICATIONS_URL + "/"),
    ("POST", CERTIFICATIONS_URL + "/"),
    ("GET", CERTIFICATIONS_URL + "/1/"),
    ("PATCH", CERTIFICATIONS_URL + "/1/"),
    ("DELETE", CERTIFICATIONS_URL + "/1/"),
]

ADMIN_ENDPOINTS = [
    ("GET", ACCOUNTS_URL + "/admin/users/"),
    ("PATCH", ACCOUNTS_URL + "/admin/users/1/group/"),
    ("PATCH", ACCOUNTS_URL + "/admin/users/1/activate/"),
]


@pytest.mark.parametrize(("method", "url"), USER_ENDPOINTS)
async def test_authentication_required(
    test_client: AsyncClient, method: str, url: str
) -> None:
    response = await test_client.request(method, url)
    assert response.status_code == 401


@pytest.mark.parametrize(("method", "url"), MODERATOR_ENDPOINTS)
async def test_moderator_required(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    method: str,
    url: str,
) -> None:
    await create_test_user(data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER)
    user_access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))[
        "access_token"
    ]

    response = await test_client.request(
        method, url, headers={"Authorization": f"Bearer {user_access_token}"}
    )
    assert response.status_code == 403


@pytest.mark.parametrize(("method", "url"), ADMIN_ENDPOINTS)
async def test_admin_required(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    method: str,
    url: str,
) -> None:
    await create_test_user(data=AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.USER)
    user_access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))[
        "access_token"
    ]

    moderator_auth_data = AUTH_DATA_ACTIVE_USER | {"email": "user2@test.com"}

    await create_test_user(data=moderator_auth_data, group_name=UserGroupEnum.MODERATOR)
    moderator_access_token = (await test_login(auth_data=moderator_auth_data))[
        "access_token"
    ]

    for access_token in (user_access_token, moderator_access_token):
        response = await test_client.request(
            method, url, headers={"Authorization": f"Bearer {access_token}"}
        )
        assert response.status_code == 403
