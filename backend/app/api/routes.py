from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.ratelimit import rate_limit
from app.database.session import get_db
from app.schemas.schemas import (
    AppointmentOut,
    BookingRequest,
    CancelRequest,
    DoctorOut,
    SlotOut,
    VoiceEndRequest,
)
from app.services import appointment_service as svc
from app.services import doctor_service, stats_service
from app.services.errors import ServiceError
from app.voice.session import registry

router = APIRouter(prefix="/api")


def _http(e: ServiceError) -> HTTPException:
    return HTTPException(status_code=e.http_status, detail={"code": e.code, "message": e.message})


@router.get("/health")
def health():
    s = get_settings()
    try:
        import pipecat  # noqa: F401
        pipecat_ok = True
    except ImportError:
        pipecat_ok = False
    missing = s.missing_voice_keys()
    return {
        "status": "ok",
        "voice": {
            "ready": pipecat_ok and not missing,
            "pipecat_installed": pipecat_ok,
            "missing_keys": missing,
            "active_calls": registry.active,
            "stt": f"ElevenLabs {s.elevenlabs_stt_model}",
            "llm": f"Gemini {s.gemini_model}",
            "tts": f"ElevenLabs {s.elevenlabs_tts_model}",
        },
    }


@router.get("/doctors", response_model=list[DoctorOut])
def doctors(speciality: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    return doctor_service.list_doctors(db, speciality, q)


@router.get("/doctors/{doctor_id}", response_model=DoctorOut)
def doctor(doctor_id: int, db: Session = Depends(get_db)):
    try:
        return doctor_service.get_doctor(db, doctor_id)
    except ServiceError as e:
        raise _http(e)


@router.get("/doctors/{doctor_id}/slots", response_model=list[SlotOut])
def doctor_slots(doctor_id: int, date_: date | None = Query(None, alias="date"),
                 only_available: bool = True, db: Session = Depends(get_db)):
    try:
        return doctor_service.list_slots(db, doctor_id, date_, only_available)
    except ServiceError as e:
        raise _http(e)


@router.get("/appointments", response_model=list[AppointmentOut])
def appointments(filter: Literal["all", "confirmed", "cancelled", "today", "upcoming"] = "all",
                 phone: str | None = None, db: Session = Depends(get_db)):
    try:
        return svc.list_appointments(db, filter, phone)
    except ServiceError as e:
        raise _http(e)


@router.get("/appointments/{appointment_id}", response_model=AppointmentOut)
def appointment(appointment_id: int, db: Session = Depends(get_db)):
    try:
        return svc.get_appointment(db, appointment_id)
    except ServiceError as e:
        raise _http(e)


@router.post("/appointments", response_model=AppointmentOut, status_code=201,
             dependencies=[Depends(rate_limit("book", 30))])
def create_appointment(body: BookingRequest, db: Session = Depends(get_db)):
    try:
        return svc.book_appointment(db, phone_number=body.phone_number, doctor_id=body.doctor_id,
                                    slot_id=body.slot_id, appointment_date=body.appointment_date,
                                    confirmation=body.confirmation, phone_confirmed=body.phone_confirmed)
    except ServiceError as e:
        raise _http(e)


@router.post("/appointments/{appointment_id}/cancel", response_model=AppointmentOut,
             dependencies=[Depends(rate_limit("cancel", 30))])
def cancel(appointment_id: int, body: CancelRequest, db: Session = Depends(get_db)):
    try:
        return svc.cancel_appointment(db, appointment_id=appointment_id, phone_number=body.phone_number,
                                      confirmation=body.confirmation, phone_confirmed=body.phone_confirmed)
    except ServiceError as e:
        raise _http(e)


@router.get("/dashboard/stats")
def dashboard(db: Session = Depends(get_db)):
    return stats_service.dashboard_stats(db)


@router.post("/voice/start", dependencies=[Depends(rate_limit("voice", 10))])
def voice_start():
    s = get_settings()
    if s.voice_provider != "elevenlabs" or s.llm_provider != "gemini":
        raise HTTPException(501, detail={"code": "provider_unsupported",
                                         "message": "This build supports VOICE_PROVIDER=elevenlabs and LLM_PROVIDER=gemini."})
    missing = s.missing_voice_keys()
    if missing:
        raise HTTPException(503, detail={"code": "missing_keys",
                                         "message": f"Set {', '.join(missing)} in .env and restart the backend."})
    try:
        import pipecat  # noqa: F401
    except ImportError:
        raise HTTPException(503, detail={"code": "pipecat_missing", "message": "Pipecat is not installed on the server."})
    session = registry.create()
    return {"call_id": session.call_id, "offer_endpoint": "/api/offer"}


@router.post("/voice/end")
async def voice_end(body: VoiceEndRequest):
    session = registry.get(body.call_id)
    if session is None:
        return {"status": "already_ended"}
    if session.stop:
        await session.stop()
    registry.remove(body.call_id)
    return {"status": "ended"}
