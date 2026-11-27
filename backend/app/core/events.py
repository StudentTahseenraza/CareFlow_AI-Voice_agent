"""In-process WebSocket hub that pushes dashboard events to every open browser tab.

`publish` is safe to call from any thread (REST handlers run in a thread pool,
voice tools run on the event loop).
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

log = logging.getLogger("careflow.events")


class EventHub:
    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._tasks: set[asyncio.Task] = set()

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    def publish(self, event_type: str, **data: Any) -> None:
        event = {"type": event_type, "ts": datetime.now(timezone.utc).isoformat(), **data}
        if self._loop is None or self._loop.is_closed():
            log.debug("event dropped (no loop bound): %s", event_type)
            return
        self._loop.call_soon_threadsafe(self._schedule, event)

    def _schedule(self, event: dict) -> None:
        task = asyncio.ensure_future(self._broadcast(event))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _broadcast(self, event: dict) -> None:
        for ws in list(self._clients):
            try:
                await ws.send_json(event)
            except Exception:  # client went away
                self._clients.discard(ws)


hub = EventHub()
