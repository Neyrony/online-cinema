from abc import ABC, abstractmethod

from schemas.accounts.activities import UserActivity


class UserActivityRepositoryInterface(ABC):
    """Abstract interface for persisting and retrieving user activity records."""

    @abstractmethod
    async def upsert_user_activity(self, user_data: UserActivity) -> dict | None:
        """Create or update a user's activity record in the database.

        Args:
            user_data: Schema containing the user's identity, status, and timestamps.

        Returns:
            The updated activity document as a dictionary, or None if the operation failed.
        """
        pass

    @abstractmethod
    async def get_all_active_user(self) -> list[dict]:
        """Retrieve all users who are currently marked as online.

        Returns:
            A list of activity documents representing online users.
        """
        pass
