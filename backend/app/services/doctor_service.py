from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import AppointmentSlot, Doctor
from app.services.errors import ServiceError
from app.services.timeutil import is_past, today_local


def _future_open_slots(db: Session) -> dict[int, list[AppointmentSlot]]:
    today = today_local()
    rows = db.scalars(
        select(AppointmentSlot)
        .where(
            AppointmentSlot.status == "available",
            AppointmentSlot.appointment_date >= today,
            AppointmentSlot.appointment_date <= today + timedelta(days=get_settings().slot_days_ahead),
        )
        .order_by(AppointmentSlot.appointment_date, AppointmentSlot.start_time)
    ).unique()
    by_doctor: dict[int, list[AppointmentSlot]] = {}
    for s in rows:
        if not is_past(s.appointment_date, s.start_time):
            by_doctor.setdefault(s.doctor_id, []).append(s)
    return by_doctor


def _summary(d: Doctor, open_slots: list[AppointmentSlot]) -> dict:
    today = today_local()
    nxt = open_slots[0] if open_slots else None
    return {
        "id": d.id,
        "name": d.name,
        "speciality": d.speciality,
        "qualification": d.qualification,
        "experience_years": d.experience_years,
        "consultation_fee": d.consultation_fee,
        "available_days": [x for x in d.available_days.split(",") if x],
        "profile_image": d.profile_image,
        "is_active": d.is_active,
        "available_slots": len(open_slots),
        "slots_today": sum(1 for s in open_slots if s.appointment_date == today),
        "next_available": f"{nxt.appointment_date.isoformat()} {nxt.start_time.strftime('%H:%M')}" if nxt else None,
        "status": "available" if open_slots else "fully_booked",
    }


def list_doctors(db: Session, speciality: str | None = None, q: str | None = None) -> list[dict]:
    stmt = select(Doctor).where(Doctor.is_active.is_(True)).order_by(Doctor.name)
    if speciality:
        stmt = stmt.where(Doctor.speciality == speciality)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(Doctor.name.ilike(like) | Doctor.speciality.ilike(like))
    open_by_doc = _future_open_slots(db)
    return [_summary(d, open_by_doc.get(d.id, [])) for d in db.scalars(stmt).unique()]


def get_doctor(db: Session, doctor_id: int) -> dict:
    d = db.get(Doctor, doctor_id)
    if d is None:
        raise ServiceError("doctor_not_found", "No doctor with that ID.")
    return _summary(d, _future_open_slots(db).get(d.id, []))


def list_slots(
    db: Session, doctor_id: int, day: date | None = None, only_available: bool = True
) -> list[AppointmentSlot]:
    if db.get(Doctor, doctor_id) is None:
        raise ServiceError("doctor_not_found", "No doctor with that ID.")
    today = today_local()
    stmt = select(AppointmentSlot).where(
        AppointmentSlot.doctor_id == doctor_id, AppointmentSlot.appointment_date >= today
    )
    if day:
        stmt = stmt.where(AppointmentSlot.appointment_date == day)
    if only_available:
        stmt = stmt.where(AppointmentSlot.status == "available")
    stmt = stmt.order_by(AppointmentSlot.appointment_date, AppointmentSlot.start_time)
    return [s for s in db.scalars(stmt).unique() if not is_past(s.appointment_date, s.start_time)]
