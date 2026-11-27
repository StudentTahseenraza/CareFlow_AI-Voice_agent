from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.events import hub

router = APIRouter()


@router.websocket("/ws/events")
async def events_ws(ws: WebSocket):
    await hub.connect(ws)
    try:
        while True:
            await ws.receive_text()  # keep-alive pings from the client
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(ws)
