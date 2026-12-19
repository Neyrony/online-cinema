import datetime
import uuid

import jwt

from config.settings import settings
from security.interface import JWTManagerInterface
from security.types import RefreshTokenPayload


class JWTManager(JWTManagerInterface):
    def __init__(self) -> None:
        self._access_secret_key = settings.JWT_ACCESS_SECRET_KEY
        self._refresh_secret_key = settings.JWT_REFRESH_SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.access_token_expires_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
        self.refresh_token_expires_days = settings.REFRESH_TOKEN_EXPIRE_DAYS

    def create_access_token(self, data: dict) -> str:
        to_encode = data.copy()

        to_encode.update(
            {
                "exp": datetime.datetime.now(datetime.timezone.utc).timestamp()
                + self.access_token_expires_minutes * 60,
            }
        )

        encoded_jwt = jwt.encode(
            to_encode, self._access_secret_key, algorithm=self.algorithm
        )
        return encoded_jwt

    def create_refresh_token(self, data: dict) -> RefreshTokenPayload:
        to_encode = data.copy()
        jti = str(uuid.uuid4())
        exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
            days=self.refresh_token_expires_days
        )
        exp_ts = exp.timestamp()

        to_encode.update(
            {
                "exp": exp_ts,
                "jti": jti,
            }
        )

        encoded_jwt = jwt.encode(
            to_encode, self._refresh_secret_key, algorithm=self.algorithm
        )
        return RefreshTokenPayload(encoded_jwt=encoded_jwt, jti=jti, exp=exp)

    def decode_access_token(self, token: str) -> dict | None:
        try:
            payload = jwt.decode(
                token,
                self._access_secret_key,
                algorithms=[self.algorithm],
                options={"require": ["exp", "sub"]},
            )
            return payload
        except jwt.InvalidTokenError:
            return None

    def decode_refresh_token(self, token: str) -> dict | None:
        try:
            payload = jwt.decode(
                token,
                self._refresh_secret_key,
                algorithms=[self.algorithm],
                options={"require": ["exp", "sub", "jti"]},
            )
            return payload
        except jwt.InvalidTokenError:
            return None


jwt_manager = JWTManager()
