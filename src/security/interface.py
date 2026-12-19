from abc import ABC, abstractmethod

from security.types import RefreshTokenPayload


class JWTManagerInterface(ABC):
    """Interface for creating and decoding JWT access and refresh tokens."""

    @abstractmethod
    def create_access_token(self, data: dict) -> str:
        """Create a signed JWT access token from the provided payload data.

        Args:
            data: Info to include in the token payload (e.g., ``sub``).

        Returns:
            Encoded JWT access token string.
        """
        pass

    @abstractmethod
    def create_refresh_token(self, data: dict) -> RefreshTokenPayload:
        """Create a signed JWT refresh token with a unique ``jti`` and expiry time.

        Args:
            data: Claims to include in the token payload (e.g., ``sub``).

        Returns:
            Dictionary containing ``encoded_jwt`` (str), ``jti`` (str),
            and ``exp`` (timezone-aware UTC datetime).
        """
        pass

    @abstractmethod
    def decode_access_token(self, token: str) -> dict | None:
        """Decode and validate a JWT access token.

        Args:
            token: Encoded JWT access token string.

        Returns:
            Decoded payload dictionary if valid, otherwise ``None``.
        """
        pass

    @abstractmethod
    def decode_refresh_token(self, token: str) -> dict | None:
        """Decode and validate a JWT refresh token.

        Args:
            token: Encoded JWT refresh token string.

        Returns:
            Decoded payload dictionary if valid, otherwise ``None``.
        """
        pass
