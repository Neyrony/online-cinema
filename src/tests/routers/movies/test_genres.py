from typing import Callable

from httpx import AsyncClient

from tests.test_data import GENRE_DATA, GENRES_URL


async def test_genre_list_success(
    test_client: AsyncClient,
    create_test_genre: Callable,
):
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
):
    response = await test_client.get(GENRES_URL + "/")

    assert response.status_code == 404
