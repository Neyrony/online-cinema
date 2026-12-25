import datetime
from typing import TypedDict


class RefreshTokenPayload(TypedDict):
    encoded_jwt: str
    jti: str
    exp: datetime.datetime
