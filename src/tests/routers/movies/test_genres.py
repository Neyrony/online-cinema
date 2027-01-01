from typing import Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums.accounts import UserGroupEnum
from database.models.movies import GenreModel
from tests.test_data import GENRE_DATA, GENRES_URL, AUTH_DATA_ACTIVE_USER


async def test_genre_list_success(
    test_client: AsyncClient,
    create_test_genre: Callable,
) -> None:
    genre = await create_test_genre(GENRE_DATA)
    response = await test_client.get(GENRES_URL + "/")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 1
    assert response_data["total_pages"] == 1
    assert response_data["prev_page"] is None
    assert response_data["next_page"] is None

    assert response_data["genres"][0]["id"] == genre.id
    assert response_data["genres"][0]["name"] == genre.name
    assert response_data["genres"][0]["amount_of_movies"] == 0


async def test_genre_list_empty(
    test_client: AsyncClient,
) -> None:
    response = await test_client.get(GENRES_URL + "/")

    assert response.status_code == 404


async def test_genre_create_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.post(
        GENRES_URL + "/",
        json=GENRE_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 201

    genre = await test_session.get(GenreModel, response.json()["id"])

    assert genre is not None
    assert genre.name == GENRE_DATA["name"]


async def test_genre_create_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    await test_client.post(
        GENRES_URL + "/",
        json=GENRE_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    response = await test_client.post(
        GENRES_URL + "/",
        json=GENRE_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_genre_get_success(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_genre: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    genre = await create_test_genre(GENRE_DATA)

    response = await test_client.get(
        GENRES_URL + f"/{genre.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == genre.id
    assert response_data["name"] == genre.name


async def test_genre_get_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        GENRES_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_genre_partial_update_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_genre: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    genre = await create_test_genre(GENRE_DATA)

    update_data = {"name": "New name"}
    response = await test_client.patch(
        GENRES_URL + f"/{genre.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    genre = await test_session.get(GenreModel, genre.id, populate_existing=True)

    assert response.json()["name"] == update_data["name"]
    assert genre is not None
    assert genre.name == update_data["name"]


async def test_genre_patch_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    update_data = {"name": "New name"}

    response = await test_client.patch(
        GENRES_URL + "/999/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_genre_partial_update_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_genre: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    genre = await create_test_genre(GENRE_DATA)

    update_data = {"name": "New name"}
    await create_test_genre(update_data)

    response = await test_client.patch(
        GENRES_URL + f"/{genre.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_delete_genre_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_genre: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    genre = await create_test_genre(GENRE_DATA)

    response = await test_client.delete(
        GENRES_URL + f"/{genre.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    genre = await test_session.get(GenreModel, genre.id, populate_existing=True)

    assert genre is None


async def test_delete_genre_not_exist(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.delete(
        GENRES_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404
