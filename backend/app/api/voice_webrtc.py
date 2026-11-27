"""WebRTC signalling for Pipecat's SmallWebRTC transport (self-hosted, no Daily)."""
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pipecat.transports.smallwebrtc.connection import SmallWebRTCConnection
from pipecat.transports.smallwebrtc.request_handler import (
    SmallWebRTCPatchRequest,
    SmallWebRTCRequest,
    SmallWebRTCRequestHandler,
)

from app.voice.pipeline import run_bot
from app.voice.session import registry

router = APIRouter()
handler = SmallWebRTCRequestHandler()


@router.post("/api/offer")
async def offer(request: SmallWebRTCRequest, background_tasks: BackgroundTasks):
    data = request.request_data if isinstance(request.request_data, dict) else {}
    call_id = data.get("call_id") or data.get("callId") or registry.claim_pending()
    if registry.get(call_id) is None:
        raise HTTPException(409, detail={"code": "no_call", "message": "Start a call first (POST /api/voice/start)."})

    async def on_connection(connection: SmallWebRTCConnection):
        background_tasks.add_task(run_bot, connection, call_id)

    return await handler.handle_web_request(request=request, webrtc_connection_callback=on_connection)


@router.patch("/api/offer")
async def ice_candidate(request: SmallWebRTCPatchRequest):
    await handler.handle_patch_request(request)
    return {"status": "success"}


async def close() -> None:
    await handler.close()
