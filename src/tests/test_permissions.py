import pytest
from httpx import AsyncClient

from tests.test_data import (
    ACCOUNTS_URL,
)

USER_ENDPOINTS = [
    ("POST", ACCOUNTS_URL + "/logout/"),
    ("POST", ACCOUNTS_URL + "/logout-all/"),
    ("POST", ACCOUNTS_URL + "/change-password/"),
    ("GET", ACCOUNTS_URL + "/me/"),
    ("GET", ACCOUNTS_URL + "/me/profile/"),
    ("PATCH", ACCOUNTS_URL + "/me/profile/"),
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
