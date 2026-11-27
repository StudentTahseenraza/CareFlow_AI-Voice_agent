"""All appointment business rules. Used by REST routes *and* the voice tools,
so the voice agent can never do anything the API would refuse."""
from __future__ import annotations

import logging
import re
from datetime import date, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.events import hub
from app.models.models import Appointment, AppointmentSlot, Doctor, Patient, utcnow
from app.schemas.schemas import AppointmentOut
from app.services.errors import ServiceError
from app.services.timeutil import (
    is_past,
    now_local,
    parse_date,
    spoken_date,
    spoken_time,
    today_local,
)

log = logging.getLogger("careflow.appointments")

SPECIALITY_ALIASES = {
    "heart": "Cardiology", "cardiologist": "Cardiology",
    "skin": "Dermatology", "dermatologist": "Dermatology",
    "child": "Pediatrics", "children": "Pediatrics", "kids": "Pediatrics", "pediatrician": "Pediatrics",
    "bone": "Orthopedics", "joint": "Orthopedics", "orthopedic": "Orthopedics",
    "women": "Gynecology", "gynaecology": "Gynecology", "gynecologist": "Gynecology",
    "general": "General Medicine", "physician": "General Medicine", "fever": "General Medicine",
    "brain": "Neurology", "neurologist": "Neurology",
    "ear": "ENT", "nose": "ENT", "throat": "ENT",
}


# ---------------------------------------------------------------- helpers
def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) != 10:
        raise ServiceError("invalid_phone", "The phone number must have exactly 10 digits.")
    return digits


def appointment_dict(appt: Appointment) -> dict:
    return AppointmentOut.model_validate(appt).model_dump(mode="json")


def appointment_details(appt: Appointment) -> dict:
    """Facts + spoken phrasing the voice agent can read back."""
    return {
        "appointment_id": appt.id,
        "doctor_name": appt.doctor.name,
        "speciality": appt.doctor.speciality,
        "appointment_date": appt.appointment_date.isoformat(),
        "start_time": appt.appointment_time.strftime("%H:%M"),
        "spoken_date": spoken_date(appt.appointment_date),
        "spoken_time": spoken_time(appt.appointment_time),
        "status": appt.status,
    }


def _slot_option(slot: AppointmentSlot) -> dict:
    d = slot.doctor
    return {
        "slot_id": slot.id,
        "doctor_id": d.id,
        "doctor_name": d.name,
        "speciality": d.speciality,
        "consultation_fee": d.consultation_fee,
        "appointment_date": slot.appointment_date.isoformat(),
        "start_time": slot.start_time.strftime("%H:%M"),
        "spoken_date": spoken_date(slot.appointment_date),
        "spoken_time": spoken_time(slot.start_time),
    }


# ----------------------------------------------------------- availability
def check_availability(
    db: Session,
    speciality: str | None = None,
    doctor_name: str | None = None,
    appointment_date: str | date | None = None,
    limit: int = 3,
    offset: int = 0,
) -> dict:
    day = parse_date(appointment_date)
    today = today_local()
    if day and day < today:
        raise ServiceError("past_date", "That date has already passed.")

    stmt = select(Doctor).where(Doctor.is_active.is_(True))
    if speciality:
        term = SPECIALITY_ALIASES.get(speciality.strip().lower(), speciality.strip())
        stmt = stmt.where(Doctor.speciality.ilike(f"%{term}%"))
    if doctor_name:
        name = re.sub(r"(?i)^dr\.?\s*", "", doctor_name.strip())
        stmt = stmt.where(Doctor.name.ilike(f"%{name}%"))
    doctors = list(db.scalars(stmt).unique())

    all_specialities = sorted({d for d in db.scalars(select(Doctor.speciality).where(Doctor.is_active.is_(True)))})
    if not doctors:
        return {
            "found": False,
            "reason": "no_matching_doctor",
            "message": "No active doctor matches that request.",
            "available_specialities": all_specialities,
        }

    slot_stmt = (
        select(AppointmentSlot)
        .where(
            AppointmentSlot.doctor_id.in_([d.id for d in doctors]),
            AppointmentSlot.status == "available",
        )
        .order_by(AppointmentSlot.appointment_date, AppointmentSlot.start_time)
    )
    if day:
        slot_stmt = slot_stmt.where(AppointmentSlot.appointment_date == day)
    else:
        slot_stmt = slot_stmt.where(
            AppointmentSlot.appointment_date >= today,
            AppointmentSlot.appointment_date <= today + timedelta(days=get_settings().slot_days_ahead),
        )
    slots = [s for s in db.scalars(slot_stmt).unique() if not is_past(s.appointment_date, s.start_time)]

    # earliest slot of each doctor first so the caller hears different doctors, then the rest
    primary, rest, seen = [], [], set()
    for s in slots:
        (rest if s.doctor_id in seen else primary).append(s)
        seen.add(s.doctor_id)
    ordered = primary + rest
    page = ordered[offset : offset + limit]

    if not page:
        return {
            "found": False,
            "reason": "no_slots",
            "message": "No open slots for that request." if not offset else "No more options.",
            "matching_doctors": [d.name for d in doctors],
            "available_specialities": all_specialities,
        }
    return {
        "found": True,
        "options": [_slot_option(s) for s in page],
        "total_matching": len(ordered),
        "has_more": offset + limit < len(ordered),
        "message": "Offer at most these options. Never mention slots that are not listed.",
    }


def _reload(db: Session, appointment_id: int) -> Appointment:
    """Fresh copy with patient + doctor eagerly loaded (safe to serialise after the session closes)."""
    return db.execute(
        select(Appointment).where(Appointment.id == appointment_id).execution_options(populate_existing=True)
    ).unique().scalar_one()


# ---------------------------------------------------------------- booking
def _get_or_create_patient(db: Session, phone: str) -> Patient:
    patient = db.scalar(select(Patient).where(Patient.phone_number == phone))
    if patient:
        return patient
    try:
        with db.begin_nested():
            patient = Patient(phone_number=phone)
            db.add(patient)
            db.flush()
    except IntegrityError:  # created concurrently
        patient = db.scalar(select(Patient).where(Patient.phone_number == phone))
    return patient


def book_appointment(
    db: Session,
    *,
    phone_number: str,
    doctor_id: int,
    slot_id: int,
    appointment_date: str | date | None,
    confirmation: bool,
    phone_confirmed: bool,
    call_id: str | None = None,
) -> Appointment:
    phone = normalize_phone(phone_number)
    if not phone_confirmed:
        raise ServiceError("phone_not_confirmed", "The phone number has not been confirmed by the patient.")
    if not confirmation:
        raise ServiceError("confirmation_required", "The patient has not explicitly approved this booking.")

    slot = db.get(AppointmentSlot, slot_id)
    if slot is None:
        raise ServiceError("slot_not_found", "That slot does not exist.")
    if slot.doctor_id != doctor_id:
        raise ServiceError("doctor_mismatch", "That slot does not belong to the selected doctor.")
    requested = parse_date(appointment_date)
    if requested and requested != slot.appointment_date:
        raise ServiceError("date_mismatch", "That slot is on a different date.")
    if is_past(slot.appointment_date, slot.start_time):
        raise ServiceError("past_slot", "That slot is in the past.")

    try:
        patient = _get_or_create_patient(db, phone)
        # Atomic compare-and-set: only one concurrent caller can flip available -> booked.
        claimed = db.execute(
            update(AppointmentSlot)
            .where(AppointmentSlot.id == slot_id, AppointmentSlot.status == "available")
            .values(status="booked")
        )
        if claimed.rowcount != 1:
            db.rollback()
            raise ServiceError("slot_unavailable", "That slot has just been booked by someone else.")
        appt = Appointment(
            patient_id=patient.id,
            doctor_id=slot.doctor_id,
            slot_id=slot.id,
            appointment_date=slot.appointment_date,
            appointment_time=slot.start_time,
            status="confirmed",
        )
        db.add(appt)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ServiceError("slot_unavailable", "That slot has just been booked by someone else.") from None

    appt = _reload(db, appt.id)
    log.info("booked appointment %s (slot %s)", appt.id, slot_id)
    hub.publish("booking_created", appointment=appointment_dict(appt), call_id=call_id)
    return appt


# ------------------------------------------------------------ retrieval
def list_appointments(
    db: Session, filter_: str = "all", phone_number: str | None = None
) -> list[Appointment]:
    stmt = select(Appointment).order_by(Appointment.updated_at.desc(), Appointment.id.desc())
    if phone_number:
        stmt = stmt.join(Patient, Appointment.patient_id == Patient.id).where(
            Patient.phone_number == normalize_phone(phone_number)
        )
    rows = list(db.scalars(stmt).unique())
    today, now = today_local(), now_local()
    if filter_ == "confirmed":
        rows = [a for a in rows if a.status == "confirmed"]
    elif filter_ == "cancelled":
        rows = [a for a in rows if a.status == "cancelled"]
    elif filter_ == "today":
        rows = [a for a in rows if a.appointment_date == today]
    elif filter_ == "upcoming":
        rows = [
            a for a in rows
            if a.status == "confirmed" and not is_past(a.appointment_date, a.appointment_time)
        ]
    elif filter_ != "all":
        raise ServiceError("invalid_filter", "filter must be all, confirmed, cancelled, today or upcoming.")
    return rows


def upcoming_for_phone(db: Session, phone_number: str) -> list[Appointment]:
    rows = list_appointments(db, "upcoming", phone_number)
    return sorted(rows, key=lambda a: (a.appointment_date, a.appointment_time))


def get_appointment(db: Session, appointment_id: int) -> Appointment:
    appt = db.get(Appointment, appointment_id)
    if appt is None:
        raise ServiceError("appointment_not_found", "No appointment with that ID.")
    return appt


# ---------------------------------------------------------- cancellation
def cancel_appointment(
    db: Session,
    *,
    appointment_id: int,
    phone_number: str,
    confirmation: bool,
    phone_confirmed: bool = True,
    call_id: str | None = None,
) -> Appointment:
    phone = normalize_phone(phone_number)
    if not phone_confirmed:
        raise ServiceError("phone_not_confirmed", "The phone number has not been confirmed by the patient.")
    appt = get_appointment(db, appointment_id)
    if appt.patient.phone_number != phone:
        # Same answer whether the ID exists or not for this number would leak less,
        # but a distinct code keeps the API testable and the voice agent honest.
        raise ServiceError("phone_mismatch", "That appointment does not belong to this phone number.")
    if not confirmation:
        raise ServiceError("confirmation_required", "The patient has not explicitly confirmed the cancellation.")
    if appt.status == "cancelled":
        raise ServiceError("already_cancelled", "That appointment is already cancelled.")
    if is_past(appt.appointment_date, appt.appointment_time):
        raise ServiceError("past_appointment", "Past appointments cannot be cancelled.")

    changed = db.execute(
        update(Appointment)
        .where(Appointment.id == appointment_id, Appointment.status == "confirmed")
        .values(status="cancelled", updated_at=utcnow())
    )
    if changed.rowcount != 1:
        db.rollback()
        raise ServiceError("already_cancelled", "That appointment is already cancelled.")
    db.execute(
        update(AppointmentSlot).where(AppointmentSlot.id == appt.slot_id).values(status="available")
    )
    db.commit()

    appt = _reload(db, appointment_id)
    log.info("cancelled appointment %s", appointment_id)
    hub.publish("appointment_cancelled", appointment=appointment_dict(appt), call_id=call_id)
    return appt
