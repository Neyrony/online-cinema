from fastapi import WebSocket, WebSocketDisconnect

from schemas.accounts.activities import UserActivity
from user_activities.interfaces import WebSocketActivityManagerInterface


class WebSocketActivityManager(WebSocketActivityManagerInterface):
    def __init__(self):
        self.connections: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_data: UserActivity) -> None:
        user_websockets = self.connections.setdefault(user_data.email, [])
        user_websockets.append(websocket)

        if len(user_websockets) == 1:
            await self.broadcast(
                {
                    "event": "user_connected",
                    "user": user_data.model_dump(mode="json"),
                },
                user_data.email,
            )

    async def disconnect(self, websocket: WebSocket, user_data: UserActivity) -> None:
        if (
            user_data.email in self.connections
            and websocket in self.connections[user_data.email]
        ):
            self.connections[user_data.email].remove(websocket)
            if len(self.connections[user_data.email]) == 0:
                del self.connections[user_data.email]
                await self.broadcast(
                    {
                        "event": "user_disconnected",
                        "user": user_data.model_dump(mode="json"),
                    }
                )

    async def broadcast(self, message: dict, exclude: str | None = None) -> None:
        for email, connections in self.connections.copy().items():
            if email != exclude:
                for user_connection in connections.copy():
                    try:
                        await user_connection.send_json(message)
                    except WebSocketDisconnect:
                        pass

    async def send_personal_message(self, message: dict, email: str) -> None:
        for connection in (self.connections.get(email, [])).copy():
            try:
                await connection.send_json(message)
            except WebSocketDisconnect:
                pass
