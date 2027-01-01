import asyncio
from datetime import datetime, timezone

from fastapi import WebSocket, status, WebSocketDisconnect

from database.enums.accounts import ActivitiesEnum
from database.models.movies import CommentModel
from schemas.accounts.activities import UserActivity
from security.interface import JWTManagerInterface
from user_activities.interfaces import (
    UserActivityRepositoryInterface,
    WebSocketActivityManagerInterface,
    UserActivityServiceInterface,
)


class UserActivityService(UserActivityServiceInterface):
    def __init__(
        self,
        repo: UserActivityRepositoryInterface,
        manager: WebSocketActivityManagerInterface,
        jwt_manager: JWTManagerInterface,
    ) -> None:
        self.repo = repo
        self.manager = manager
        self.jwt_manager = jwt_manager

    async def process(self, websocket: WebSocket) -> None:
        await websocket.accept()

        try:
            data = await asyncio.wait_for(websocket.receive_json(), timeout=30)
        except asyncio.TimeoutError:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION, reason="Authorization timeout"
            )
            return
        except (WebSocketDisconnect, ValueError):
            return

        if not isinstance(data, dict):
            await websocket.close(
                code=status.WS_1003_UNSUPPORTED_DATA, reason="Unsupported data type"
            )
            return

        access_token = data.get("token")

        if not isinstance(access_token, str):
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION, reason="Authorization absence"
            )
            return

        payload = self.jwt_manager.decode_access_token(token=access_token)

        if payload is None:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION, reason="Authorization invalid"
            )
            return

        email = payload["sub"]
        user_activity = UserActivity(
            email=email,
            status=ActivitiesEnum.ONLINE,
            connected_at=datetime.now(timezone.utc),
        )

        is_upserted = await self.repo.upsert_user_activity(user_activity)

        if is_upserted is None:
            await websocket.close(
                code=status.WS_1011_INTERNAL_ERROR, reason="Internal server error"
            )
            return

        await self.manager.connect(websocket=websocket, user_data=user_activity)

        online_users = await self.repo.get_all_active_user()

        await self.manager.send_personal_message(
            message={
                "event": "online_users",
                "users": [
                    UserActivity(**user).model_dump(mode="json")
                    for user in online_users
                ],
            },
            email=email,
        )

        try:
            while True:
                await websocket.receive_json()
        except WebSocketDisconnect:
            disconnected_user_data = UserActivity(
                email=user_activity.email,
                status=ActivitiesEnum.OFFLINE,
                disconnected_at=datetime.now(timezone.utc),
            )
            await self.manager.disconnect(websocket, user_data=disconnected_user_data)
            await self.repo.upsert_user_activity(disconnected_user_data)

    async def notify_comment_reply(
        self,
        receiver_email: str,
        from_user_id: int,
        comment: CommentModel,
        new_comment: CommentModel,
    ) -> None:
        await self.manager.send_personal_message(
            message={
                "event": "comment_reply",
                "movie_id": comment.movie_id,
                "parent_comment_id": comment.id,
                "reply_id": new_comment.id,
                "from_user_id": from_user_id,
                "content": new_comment.content,
                "created_at": new_comment.created_at.isoformat(),
            },
            email=receiver_email,
        )

    async def notify_comment_like(
        self,
        receiver_email: str,
        from_user_id: int,
        comment: CommentModel,
    ) -> None:
        await self.manager.send_personal_message(
            message={
                "event": "comment_like",
                "movie_id": comment.movie_id,
                "comment_id": comment.id,
                "comment_preview": comment.content[:50],
                "from_user_id": from_user_id,
            },
            email=receiver_email,
        )
