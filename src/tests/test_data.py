from datetime import datetime, timezone

from database.enums.accounts import GenderEnum
from main import api_version_prefix

AUTH_DATA_NOT_ACTIVE_USER = {
    "email": "user@test.com",
    "password": "Test12345!",
}
AUTH_DATA_ACTIVE_USER = {
    "email": "user1@test.com",
    "password": "Test12345!",
    "is_active": True,
}

PROFILE_DATA = {
    "first_name": "Test",
    "last_name": "User",
    "gender": GenderEnum.MALE,
    "date_of_birth": datetime.now(timezone.utc).date().isoformat(),
    "info": "Test info",
}

GENRE_DATA = {"name": "Drama"}

ACTOR_DATA = {"name": "John Doe"}

DIRECTOR_DATA = {"name": "Bob Green"}

CERTIFICATION_DATA = {"name": "R"}

MOVIE_DATA = {
    "name": "Spider man",
    "year": 2026,
    "time": 148,
    "imdb": 9.8,
    "description": "Very cool film",
    "price": "10.2",
}

ACCOUNTS_URL = f"{api_version_prefix}/accounts"
ACTIVITIES_URL = api_version_prefix
GENRES_URL = f"{api_version_prefix}/genres"
ACTORS_URL = f"{api_version_prefix}/actors"
DIRECTORS_URL = f"{api_version_prefix}/directors"
CERTIFICATIONS_URL = f"{api_version_prefix}/certifications"
MOVIES_URL = f"{api_version_prefix}/movies"
