from main import api_version_prefix

AUTH_DATA_NOT_ACTIVE_USER = {
    "email": "user@test.com",
    "password": "Test12345!",
}
AUTH_DATA_ACTIVE_USER = {
    "email": "user@test.com",
    "password": "Test12345!",
    "is_active": True,
}

ACCOUNTS_URL = f"{api_version_prefix}/accounts"
