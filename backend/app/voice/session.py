"""Per-call state. One CallSession per active call; nothing is shared between calls."""
from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from app.core.events import hub


@dataclass
class CallSession:
    call_id: str
    created_at: float = field(default_factory=time.time)
    claimed: bool = False  # True once the browser's WebRTC offer was accepted
    conversation_state: str = "greeting"

    phone_pending: str | None = None
    phone_pending_turn: int = 0
    phone_number: str | None = None
    phone_confirmed: bool = False

    speciality: str | None = None
    doctor_id: int | None = None
    doctor_name: str | None = None
    requested_date: str | None = None
    slot_id: int | None = None

    user_turns: int = 0  # number of patient utterances heard so far
    offered_slots: dict[int, dict] = field(default_factory=dict)
    pending_action: dict | None = None  # booking/cancellation awaiting the patient's yes

    stop: Callable[[], Awaitable[None]] | None = None

    def snapshot(self) -> dict:
        return {
            "phone_number": self.phone_number or self.phone_pending,
            "phone_confirmed": self.phone_confirmed,
            "speciality": self.speciality,
            "doctor": self.doctor_name,
            "requested_date": self.requested_date,
            "slot_id": self.slot_id,
            "state": self.conversation_state,
        }

    def publish_state(self) -> None:
        hub.publish("session_state", call_id=self.call_id, state=self.snapshot())


class CallRegistry:
    def __init__(self) -> None:
        self._calls: dict[str, CallSession] = {}

    def create(self) -> CallSession:
        cutoff = time.time() - 300
        for cid in [c for c, s in self._calls.items() if not s.claimed and s.created_at < cutoff]:
            self._calls.pop(cid, None)
        session = CallSession(call_id=uuid.uuid4().hex[:12])
        self._calls[session.call_id] = session
        return session

    def get(self, call_id: str | None) -> CallSession | None:
        return self._calls.get(call_id) if call_id else None

    def claim_pending(self) -> str | None:
        """Fallback when the offer carries no call_id: take the newest unclaimed session."""
        pending = [s for s in self._calls.values() if not s.claimed]
        return max(pending, key=lambda s: s.created_at).call_id if pending else None

    def remove(self, call_id: str) -> None:
        self._calls.pop(call_id, None)

    @property
    def active(self) -> int:
        return sum(1 for s in self._calls.values() if s.claimed)


registry = CallRegistry()
