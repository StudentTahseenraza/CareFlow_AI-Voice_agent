from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import events, routes
from app.core.config import get_settings
from app.core.events import hub
from app.core.logging import setup_logging
from app.database.seed import ensure_future_slots, seed_doctors
from app.database.session import SessionLocal, init_db

log = logging.getLogger("careflow")

try:
    from app.api import voice_webrtc
except ImportError as exc:  # Pipecat not installed: dashboard + REST still work
    voice_webrtc = None
    _voice_import_error = exc


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    init_db()
    with SessionLocal() as db:
        seed_doctors(db)
        ensure_future_slots(db)
    hub.bind_loop(asyncio.get_running_loop())
    if voice_webrtc is None:
        log.warning("Voice routes disabled: %s", _voice_import_error)
    yield
    if voice_webrtc is not None:
        await voice_webrtc.close()


app = FastAPI(title="CareFlow API", version="1.0.0", lifespan=lifespan)

cfg = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=list({cfg.frontend_url, "http://localhost:5173", "http://127.0.0.1:5173"}),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(routes.router)
app.include_router(events.router)
if voice_webrtc is not None:
    app.include_router(voice_webrtc.router)
