from typing import Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums.accounts import UserGroupEnum
from database.models.movies import StarModel
from tests.test_data import AUTH_DATA_ACTIVE_USER, ACTORS_URL, ACTOR_DATA


async def test_actor_list_success(
    test_client: AsyncClient,
    create_test_actor: Callable,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    actor = await create_test_actor(ACTOR_DATA)
    response = await test_client.get(
        ACTORS_URL + "/", headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 1
    assert response_data["total_pages"] == 1
    assert response_data["prev_page"] is None
    assert response_data["next_page"] is None

    assert response_data["actors"][0]["id"] == actor.id
    assert response_data["actors"][0]["name"] == actor.name


async def test_actor_list_empty(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        ACTORS_URL + "/", headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 404


async def test_actor_create_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.post(
        ACTORS_URL + "/",
        json=ACTOR_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 201

    actor = await test_session.get(StarModel, response.json()["id"])

    assert actor is not None
    assert actor.name == ACTOR_DATA["name"]


async def test_actor_create_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    await test_client.post(
        ACTORS_URL + "/",
        json=ACTOR_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    response = await test_client.post(
        ACTORS_URL + "/",
        json=ACTOR_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_actor_get_success(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_actor: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    actor = await create_test_actor(ACTOR_DATA)

    response = await test_client.get(
        ACTORS_URL + f"/{actor.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == actor.id
    assert response_data["name"] == actor.name


async def test_actor_get_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        ACTORS_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_actor_partial_update_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_actor: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    actor = await create_test_actor(ACTOR_DATA)

    update_data = {"name": "New name"}
    response = await test_client.patch(
        ACTORS_URL + f"/{actor.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    actor = await test_session.get(StarModel, actor.id, populate_existing=True)

    assert response.json()["name"] == update_data["name"]
    assert actor is not None
    assert actor.name == update_data["name"]


async def test_actor_patch_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    update_data = {"name": "New name"}

    response = await test_client.patch(
        ACTORS_URL + "/999/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_actor_partial_update_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_actor: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    actor = await create_test_actor(ACTOR_DATA)

    update_data = {"name": "New name"}
    await create_test_actor(update_data)

    response = await test_client.patch(
        ACTORS_URL + f"/{actor.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_delete_actor_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_actor: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    actor = await create_test_actor(ACTOR_DATA)

    response = await test_client.delete(
        ACTORS_URL + f"/{actor.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    actor = await test_session.get(StarModel, actor.id, populate_existing=True)

    assert actor is None


async def test_delete_actor_not_exist(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.delete(
        ACTORS_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404
