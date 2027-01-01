from typing import Callable

from httpx import AsyncClient

from database.enums.accounts import UserGroupEnum
from tests.test_data import AUTH_DATA_ACTIVE_USER, DIRECTOR_DATA, DIRECTORS_URL


async def test_director_list_success(
    test_client: AsyncClient,
    create_test_director: Callable,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    director = await create_test_director(DIRECTOR_DATA)
    response = await test_client.get(
        DIRECTORS_URL + "/", headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 1
    assert response_data["total_pages"] == 1
    assert response_data["prev_page"] is None
    assert response_data["next_page"] is None

    assert response_data["directors"][0]["id"] == director.id
    assert response_data["directors"][0]["name"] == director.name


async def test_director_list_empty(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        DIRECTORS_URL + "/", headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 404
