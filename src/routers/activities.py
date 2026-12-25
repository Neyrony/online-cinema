from fastapi import APIRouter, WebSocket

from config.dependencies import WSServiceDep

router = APIRouter()


@router.websocket("/ws/activity/")
async def activity(websocket: WebSocket, ws_service: WSServiceDep):
    await ws_service.process(websocket=websocket)
