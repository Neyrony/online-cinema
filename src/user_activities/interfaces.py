from abc import ABC, abstractmethod

from fastapi import WebSocket

from database.models.movies import CommentModel
from schemas.accounts.activities import UserActivity


class UserActivityRepositoryInterface(ABC):
    """Abstract interface for persisting and retrieving user activity records."""

    @abstractmethod
    async def upsert_user_activity(self, user_data: UserActivity) -> dict | None:
        """Create or update a user's activity record in the database.

        Args:
            user_data: Schema containing the user's identity, status, and timestamps.

        Returns:
            The updated activity document as a dictionary,
            or None if the operation failed.
        """
        pass

    @abstractmethod
    async def get_all_active_user(self) -> list[dict]:
        """Retrieve all users who are currently marked as online.

        Returns:
            A list of activity documents representing online users.
        """
        pass


class WebSocketActivityManagerInterface(ABC):
    """Abstract interface for managing WebSocket connections
    and broadcasting user activity."""

    @abstractmethod
    async def connect(self, websocket: WebSocket, user_data: UserActivity) -> None:
        """Register a WebSocket connection and notify others
        if it is the user's first tab.

        Args:
            websocket: The active WebSocket connection to register.
            user_data: Schema containing the connected user's activity details.
        """
        pass

    @abstractmethod
    async def disconnect(self, websocket: WebSocket, user_data: UserActivity) -> None:
        """Remove a WebSocket connection and notify others
        when the user's last tab closes.

        Args:
            websocket: The WebSocket connection to remove.
            user_data: Schema containing the disconnected user's activity details.
        """
        pass

    @abstractmethod
    async def broadcast(self, message: dict, exclude: str | None = None) -> None:
        """Send a JSON message to all connected users, optionally excluding one user.

        Args:
            message: The JSON-serializable payload to broadcast.
            exclude: Optional email address to skip when broadcasting.
        """
        pass

    @abstractmethod
    async def send_personal_message(self, message: dict, email: str) -> None:
        """Send a JSON message to all active WebSocket connections of a specific user.

        Args:
            message: The JSON-serializable payload to send.
            email: The email address of the target user.
        """
        pass


class UserActivityServiceInterface(ABC):
    """Abstract interface for orchestrating user activity tracking over WebSockets."""

    @abstractmethod
    async def process(self, websocket: WebSocket) -> None:
        """Handle the full lifecycle of a user's activity WebSocket connection.

        Accepts the connection, authenticates the user via an initial JSON payload
        containing a JWT token, persists online/offline status changes, broadcasts
        activity events, and sends the current list of online users.

        Args:
            websocket: The incoming WebSocket connection to process.
        """
        pass

    @abstractmethod
    async def notify_comment_reply(
        self,
        receiver_email: str,
        from_user_id: int,
        comment: CommentModel,
        new_comment: CommentModel,
    ) -> None:
        """Send a real-time notification when a user replies to a comment.

        Args:
            receiver_email: Email address identifying the target user's WebSocket.
            from_user_id: ID of the user who created the reply.
            comment: The parent comment that received the reply.
            new_comment: The newly created reply comment.
        """
        pass

    @abstractmethod
    async def notify_comment_like(
        self,
        receiver_email: str,
        from_user_id: int,
        comment: CommentModel,
    ) -> None:
        """Send a real-time notification when a user likes a comment.

        Args:
            receiver_email: Email address identifying the target user's WebSocket.
            from_user_id: ID of the user who liked the comment.
            comment: The comment that received the like.
        """
        pass
