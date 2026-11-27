"""Fictional demo data. Run `python -m app.database.seed` or let the app seed on startup."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import SessionLocal, init_db
from app.models.models import AppointmentSlot, Doctor
from app.services.timeutil import today_local, weekday_abbr

DOCTORS = [
    ("Dr. Ananya Rao", "Cardiology", "MD, DM (Cardiology)", 14, 1200, "Mon,Tue,Thu,Fri"),
    ("Dr. Vikram Menon", "Dermatology", "MD (Dermatology)", 9, 800, "Mon,Wed,Fri,Sat"),
    ("Dr. Sara Thomas", "Pediatrics", "MD (Pediatrics)", 11, 700, "Mon,Tue,Wed,Thu,Fri"),
    ("Dr. Rohan Iyer", "Orthopedics", "MS (Orthopaedics)", 16, 1000, "Tue,Wed,Thu,Sat"),
    ("Dr. Meera Kulkarni", "Gynecology", "MD, DGO", 13, 900, "Mon,Tue,Thu,Fri"),
    ("Dr. Arjun Nair", "General Medicine", "MBBS, MD (Medicine)", 8, 500, "Mon,Tue,Wed,Thu,Fri,Sat"),
    ("Dr. Kavya Reddy", "Neurology", "DM (Neurology)", 12, 1500, "Wed,Thu,Fri"),
    ("Dr. Imran Shaikh", "ENT", "MS (ENT)", 10, 800, "Mon,Tue,Wed,Sat"),
]

# 30-minute slots: 09:00-12:30 and 15:00-17:30
SLOT_STARTS = [time(9, 0), time(9, 30), time(10, 0), time(10, 30), time(11, 0), time(11, 30), time(12, 0),
               time(15, 0), time(15, 30), time(16, 0), time(16, 30), time(17, 0)]


def seed_doctors(db: Session) -> int:
    if db.scalar(select(Doctor.id).limit(1)) is not None:
        return 0
    for name, spec, qual, yrs, fee, days in DOCTORS:
        db.add(Doctor(name=name, speciality=spec, qualification=qual, experience_years=yrs,
                      consultation_fee=fee, available_days=days))
    db.commit()
    return len(DOCTORS)


def ensure_future_slots(db: Session, days: int | None = None) -> int:
    """Idempotently create slots for the next N days so the demo never runs dry."""
    days = days or get_settings().slot_days_ahead
    today = today_local()
    created = 0
    for doc in db.scalars(select(Doctor).where(Doctor.is_active.is_(True))):
        working = set(doc.available_days.split(","))
        existing = set(
            db.execute(
                select(AppointmentSlot.appointment_date, AppointmentSlot.start_time).where(
                    AppointmentSlot.doctor_id == doc.id, AppointmentSlot.appointment_date >= today
                )
            ).all()
        )
        for offset in range(days + 1):
            d: date = today + timedelta(days=offset)
            if weekday_abbr(d) not in working:
                continue
            for start in SLOT_STARTS:
                if (d, start) in existing:
                    continue
                end = (datetime.combine(d, start) + timedelta(minutes=30)).time()
                db.add(AppointmentSlot(doctor_id=doc.id, appointment_date=d, start_time=start,
                                       end_time=end, status="available"))
                created += 1
    db.commit()
    return created


def run() -> None:
    init_db()
    with SessionLocal() as db:
        print(f"doctors added: {seed_doctors(db)}")
        print(f"slots added:   {ensure_future_slots(db)}")


if __name__ == "__main__":
    run()
