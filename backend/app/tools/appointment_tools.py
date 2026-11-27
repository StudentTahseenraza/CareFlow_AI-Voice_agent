"""The functions the LLM can call. Each is a real backend operation against SQLite.

Safety rules enforced here (not just in the prompt):
  * phone number must be read back and confirmed by the patient in a *later* turn;
  * a booking/cancellation needs a first call that returns the details, then a second
    call with confirmation=true made after the patient spoke again;
  * only slots that were actually offered during this call can be booked.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.core.events import hub
from app.database.session import SessionLocal
from app.services import appointment_service as svc
from app.services.errors import ServiceError
from app.services.timeutil import spoken_digits
from app.voice.session import CallSession

log = logging.getLogger("careflow.tools")

FRIENDLY = {
    "set_phone_number": "Heard phone number",
    "confirm_phone_number": "Phone number confirmation",
    "check_doctor_availability": "Checking doctor availability",
    "book_appointment": "Booking appointment",
    "cancel_appointment": "Cancelling appointment",
}


def _bool(v: Any) -> bool:
    if isinstance(v, str):
        return v.strip().lower() in {"true", "yes", "1"}
    return bool(v)


def _int(v: Any) -> int | None:
    return None if v in (None, "") else int(float(v))


class AppointmentTools:
    def __init__(self, session: CallSession, session_factory: Callable[[], Session] = SessionLocal):
        self.s = session
        self.factory = session_factory

    # ---- plumbing
    async def _db(self, fn: Callable[[Session], Any]) -> Any:
        def run() -> Any:
            with self.factory() as db:
                return fn(db)

        return await asyncio.to_thread(run)

    async def dispatch(self, name: str, args: dict | None) -> dict:
        """Run one tool, publish dashboard events, never raise."""
        args = dict(args or {})
        tool_call_id = uuid.uuid4().hex[:8]
        hub.publish("tool_call", call_id=self.s.call_id, tool_call_id=tool_call_id,
                    name=name, label=FRIENDLY.get(name, name), args=args)
        handler = getattr(self, name, None)
        try:
            if handler is None:
                raise ServiceError("unknown_tool", f"Unknown tool {name}.")
            result = await handler(**args)
        except ServiceError as e:
            result = {"success": False, "error_code": e.code, "message": e.message}
        except TypeError as e:
            result = {"success": False, "error_code": "bad_arguments", "message": f"Invalid arguments: {e}"}
        except Exception:
            log.exception("tool %s failed", name)
            result = {"success": False, "error_code": "internal_error",
                      "message": "Something went wrong on our side. Apologise and ask the patient to try again."}
        ok = bool(result.get("success", result.get("found", result.get("ok", False))))
        hub.publish("tool_result", call_id=self.s.call_id, tool_call_id=tool_call_id, name=name,
                    ok=ok, summary=result.get("message", ""))
        self.s.publish_state()
        return result

    # ---- identification
    async def set_phone_number(self, phone_number: str) -> dict:
        try:
            phone = svc.normalize_phone(phone_number)
        except ServiceError as e:
            return {"success": False, "error_code": e.code,
                    "message": f"{e.message} Ask the patient to repeat the whole number."}
        s = self.s
        s.phone_pending, s.phone_pending_turn = phone, s.user_turns
        s.phone_confirmed = False
        s.phone_number = None
        s.conversation_state = "confirming_phone"
        return {"success": True, "digits_to_read_back": spoken_digits(phone),
                "message": "Read these digits back one by one and ask if they are correct. Do not proceed yet."}

    async def confirm_phone_number(self, confirmed: bool) -> dict:
        s = self.s
        if not s.phone_pending:
            return {"success": False, "error_code": "no_pending_number",
                    "message": "No number to confirm. Ask for the phone number first."}
        if s.user_turns <= s.phone_pending_turn:
            return {"success": False, "error_code": "patient_has_not_answered",
                    "message": "Read the number back and wait for the patient's answer before confirming."}
        if _bool(confirmed):
            s.phone_number, s.phone_confirmed = s.phone_pending, True
            s.conversation_state = "identified"
            return {"success": True, "message": "Phone number confirmed. Ask how you can help."}
        s.phone_pending = s.phone_number = None
        s.phone_confirmed = False
        s.conversation_state = "awaiting_phone"
        return {"success": True, "message": "Number discarded. Ask the patient to say it again."}

    def _require_identity(self, phone_number: str) -> str:
        s = self.s
        if not s.phone_confirmed or not s.phone_number:
            raise ServiceError("phone_not_confirmed",
                               "The phone number is not confirmed yet. Collect, read back and confirm it first.")
        if svc.normalize_phone(phone_number) != s.phone_number:
            raise ServiceError("phone_mismatch", "Use only the phone number confirmed during this call.")
        return s.phone_number

    # ---- availability
    async def check_doctor_availability(self, speciality: str | None = None, doctor_name: str | None = None,
                                        appointment_date: str | None = None, offset: int | None = 0) -> dict:
        result = await self._db(lambda db: svc.check_availability(
            db, speciality, doctor_name, appointment_date, limit=3, offset=_int(offset) or 0))
        s = self.s
        s.speciality, s.requested_date = speciality or s.speciality, appointment_date or s.requested_date
        if result.get("found"):
            for opt in result["options"]:
                s.offered_slots[opt["slot_id"]] = opt
            s.conversation_state = "offering_slots"
            result["success"] = True
        return result

    # ---- booking
    async def book_appointment(self, phone_number: str, doctor_id: int, slot_id: int,
                               appointment_date: str | None = None, confirmation: bool = False) -> dict:
        s = self.s
        phone = self._require_identity(phone_number)
        doctor_id, slot_id = int(doctor_id), int(slot_id)
        offered = s.offered_slots.get(slot_id)
        if offered is None:
            raise ServiceError("slot_not_offered", "That slot was not offered in this call. Check availability first.")
        if offered["doctor_id"] != doctor_id:
            raise ServiceError("doctor_mismatch", "That slot belongs to a different doctor.")

        action = {"type": "book", "slot_id": slot_id}
        if not _bool(confirmation):
            s.pending_action = {**action, "turn": s.user_turns}
            s.doctor_name, s.slot_id = offered["doctor_name"], slot_id
            s.conversation_state = "confirming_booking"
            return {"success": False, "status": "needs_confirmation",
                    "details": {k: offered[k] for k in ("doctor_name", "speciality", "spoken_date", "spoken_time")},
                    "message": "Read the doctor, date and time back and ask whether to book. "
                               "Call again with confirmation=true only after the patient says yes."}
        p = s.pending_action
        if not p or p["type"] != "book" or p["slot_id"] != slot_id:
            raise ServiceError("confirmation_required", "Read the details back and get the patient's approval first.")
        if s.user_turns <= p["turn"]:
            raise ServiceError("patient_has_not_answered", "Wait for the patient's answer before confirming.")

        appt = await self._db(lambda db: svc.book_appointment(
            db, phone_number=phone, doctor_id=doctor_id, slot_id=slot_id, appointment_date=appointment_date,
            confirmation=True, phone_confirmed=s.phone_confirmed, call_id=s.call_id))
        s.pending_action = None
        s.conversation_state = "booked"
        return {"success": True, **svc.appointment_details(appt),
                "message": "Booked. Read the appointment ID, doctor, date and time to the patient."}

    # ---- cancellation
    async def cancel_appointment(self, phone_number: str, appointment_id: int | None = None,
                                 confirmation: bool = False) -> dict:
        s = self.s
        phone = self._require_identity(phone_number)
        upcoming = await self._db(lambda db: [svc.appointment_details(a) for a in svc.upcoming_for_phone(db, phone)])
        if not upcoming:
            return {"success": False, "error_code": "no_appointments",
                    "message": "There are no upcoming appointments for this number."}
        appt_id = _int(appointment_id)
        if appt_id is None and len(upcoming) == 1:
            appt_id = upcoming[0]["appointment_id"]
        if appt_id is None:
            s.conversation_state = "choosing_cancellation"
            return {"success": False, "status": "needs_selection", "appointments": upcoming,
                    "message": "Read these out and ask which one to cancel."}
        chosen = next((a for a in upcoming if a["appointment_id"] == appt_id), None)
        if chosen is None:
            raise ServiceError("appointment_not_found", "That appointment is not among this number's upcoming ones.")

        if not _bool(confirmation):
            s.pending_action = {"type": "cancel", "appointment_id": appt_id, "turn": s.user_turns}
            s.conversation_state = "confirming_cancellation"
            return {"success": False, "status": "needs_confirmation", "details": chosen,
                    "message": "Read the doctor, date and time back and ask the patient to confirm the cancellation. "
                               "Call again with confirmation=true only after they say yes."}
        p = s.pending_action
        if not p or p["type"] != "cancel" or p["appointment_id"] != appt_id:
            raise ServiceError("confirmation_required", "Read the details back and get the patient's confirmation first.")
        if s.user_turns <= p["turn"]:
            raise ServiceError("patient_has_not_answered", "Wait for the patient's answer before confirming.")

        appt = await self._db(lambda db: svc.cancel_appointment(
            db, appointment_id=appt_id, phone_number=phone, confirmation=True,
            phone_confirmed=s.phone_confirmed, call_id=s.call_id))
        s.pending_action = None
        s.conversation_state = "cancelled"
        return {"success": True, **svc.appointment_details(appt),
                "message": "Cancelled. Tell the patient the appointment is cancelled."}
