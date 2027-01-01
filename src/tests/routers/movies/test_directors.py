from typing import Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums.accounts import UserGroupEnum
from database.models.movies import DirectorModel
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


async def test_director_create_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.post(
        DIRECTORS_URL + "/",
        json=DIRECTOR_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 201

    director = await test_session.get(DirectorModel, response.json()["id"])

    assert director is not None
    assert director.name == DIRECTOR_DATA["name"]


async def test_director_create_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    await test_client.post(
        DIRECTORS_URL + "/",
        json=DIRECTOR_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    response = await test_client.post(
        DIRECTORS_URL + "/",
        json=DIRECTOR_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_director_get_success(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_director: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    director = await create_test_director(DIRECTOR_DATA)

    response = await test_client.get(
        DIRECTORS_URL + f"/{director.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == director.id
    assert response_data["name"] == director.name


async def test_director_get_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        DIRECTORS_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_director_partial_update_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_director: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    director = await create_test_director(DIRECTOR_DATA)

    update_data = {"name": "New name"}
    response = await test_client.patch(
        DIRECTORS_URL + f"/{director.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    director = await test_session.get(
        DirectorModel, director.id, populate_existing=True
    )

    assert response.json()["name"] == update_data["name"]
    assert director is not None
    assert director.name == update_data["name"]


async def test_director_patch_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    update_data = {"name": "New name"}

    response = await test_client.patch(
        DIRECTORS_URL + "/999/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_director_partial_update_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_director: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    director = await create_test_director(DIRECTOR_DATA)

    update_data = {"name": "New name"}
    await create_test_director(update_data)

    response = await test_client.patch(
        DIRECTORS_URL + f"/{director.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_delete_director_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_director: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    director = await create_test_director(DIRECTOR_DATA)

    response = await test_client.delete(
        DIRECTORS_URL + f"/{director.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    director = await test_session.get(
        DirectorModel, director.id, populate_existing=True
    )

    assert director is None


async def test_delete_director_not_exist(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.delete(
        DIRECTORS_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404
