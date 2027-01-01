from typing import Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from database.enums.accounts import UserGroupEnum
from database.models.movies import CertificationModel
from tests.test_data import (
    AUTH_DATA_ACTIVE_USER,
    CERTIFICATION_DATA,
    CERTIFICATIONS_URL,
    MOVIE_DATA,
)


async def test_certification_list_success(
    test_client: AsyncClient,
    create_test_certification: Callable,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    certification = await create_test_certification(CERTIFICATION_DATA)
    response = await test_client.get(
        CERTIFICATIONS_URL + "/", headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["total_items"] == 1
    assert response_data["total_pages"] == 1
    assert response_data["prev_page"] is None
    assert response_data["next_page"] is None

    assert response_data["certifications"][0]["id"] == certification.id
    assert response_data["certifications"][0]["name"] == certification.name


async def test_certification_list_empty(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        CERTIFICATIONS_URL + "/", headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 404


async def test_certification_create_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.post(
        CERTIFICATIONS_URL + "/",
        json=CERTIFICATION_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 201

    certification = await test_session.get(CertificationModel, response.json()["id"])

    assert certification is not None
    assert certification.name == CERTIFICATION_DATA["name"]


async def test_certification_create_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    await test_client.post(
        CERTIFICATIONS_URL + "/",
        json=CERTIFICATION_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    response = await test_client.post(
        CERTIFICATIONS_URL + "/",
        json=CERTIFICATION_DATA,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_certification_get_success(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_certification: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    certification = await create_test_certification(CERTIFICATION_DATA)

    response = await test_client.get(
        CERTIFICATIONS_URL + f"/{certification.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["id"] == certification.id
    assert response_data["name"] == certification.name


async def test_certification_get_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.get(
        CERTIFICATIONS_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_certification_partial_update_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_certification: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    certification = await create_test_certification(CERTIFICATION_DATA)

    update_data = {"name": "New name"}
    response = await test_client.patch(
        CERTIFICATIONS_URL + f"/{certification.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    certification = await test_session.get(
        CertificationModel, certification.id, populate_existing=True
    )

    assert response.json()["name"] == update_data["name"]
    assert certification is not None
    assert certification.name == update_data["name"]


async def test_certification_patch_not_found(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    update_data = {"name": "New name"}

    response = await test_client.patch(
        CERTIFICATIONS_URL + "/999/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_certification_partial_update_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_certification: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    certification = await create_test_certification(CERTIFICATION_DATA)

    update_data = {"name": "New name"}
    await create_test_certification(update_data)

    response = await test_client.patch(
        CERTIFICATIONS_URL + f"/{certification.id}/",
        json=update_data,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409


async def test_delete_certification_success(
    test_session: AsyncSession,
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_certification: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    certification = await create_test_certification(CERTIFICATION_DATA)

    response = await test_client.delete(
        CERTIFICATIONS_URL + f"/{certification.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200

    certification = await test_session.get(
        CertificationModel, certification.id, populate_existing=True
    )

    assert certification is None


async def test_delete_certification_not_exist(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]

    response = await test_client.delete(
        CERTIFICATIONS_URL + "/999/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 404


async def test_delete_certification_conflict(
    test_client: AsyncClient,
    create_test_user: Callable,
    test_login: Callable,
    create_test_certification: Callable,
    create_test_movie: Callable,
) -> None:
    await create_test_user(AUTH_DATA_ACTIVE_USER, group_name=UserGroupEnum.MODERATOR)
    access_token = (await test_login(auth_data=AUTH_DATA_ACTIVE_USER))["access_token"]
    certification = await create_test_certification(CERTIFICATION_DATA)
    await create_test_movie(MOVIE_DATA | {"certification": certification})

    response = await test_client.delete(
        CERTIFICATIONS_URL + f"/{certification.id}/",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 409
