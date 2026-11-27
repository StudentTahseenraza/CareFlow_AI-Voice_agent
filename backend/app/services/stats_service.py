"""Every dashboard number is computed from the database here."""
from __future__ import annotations

from collections import Counter
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.models import Appointment, AppointmentSlot, Doctor
from app.schemas.schemas import AppointmentOut
from app.services.timeutil import is_past, today_local


def dashboard_stats(db: Session) -> dict:
    today = today_local()
    active_ids = select(Doctor.id).where(Doctor.is_active.is_(True))

    total_doctors = db.scalar(select(func.count()).select_from(Doctor).where(Doctor.is_active.is_(True))) or 0
    appts = list(db.scalars(select(Appointment)).unique())
    confirmed = [a for a in appts if a.status == "confirmed"]
    cancelled = [a for a in appts if a.status == "cancelled"]

    today_slots = list(
        db.scalars(
            select(AppointmentSlot).where(
                AppointmentSlot.appointment_date == today, AppointmentSlot.doctor_id.in_(active_ids)
            )
        ).unique()
    )
    open_today = [s for s in today_slots if s.status == "available" and not is_past(s.appointment_date, s.start_time)]

    by_hour: dict[str, dict] = {}
    for s in today_slots:
        h = f"{s.start_time.hour:02d}:00"
        row = by_hour.setdefault(h, {"hour": h, "booked": 0, "open": 0})
        if s.status == "booked":
            row["booked"] += 1
        elif not is_past(s.appointment_date, s.start_time):
            row["open"] += 1

    by_day = []
    for i in range(7):
        d = today + timedelta(days=i)
        by_day.append(
            {
                "date": d.isoformat(),
                "confirmed": sum(1 for a in confirmed if a.appointment_date == d),
                "cancelled": sum(1 for a in cancelled if a.appointment_date == d),
            }
        )

    spec = Counter(a.speciality for a in confirmed)
    recent = sorted(appts, key=lambda a: (a.updated_at, a.id), reverse=True)[:8]

    return {
        "total_doctors": total_doctors,
        "available_slots_today": len(open_today),
        "total_appointments": len(appts),
        "confirmed": len(confirmed),
        "cancelled": len(cancelled),
        "today_appointments": sum(1 for a in confirmed if a.appointment_date == today),
        "today_by_hour": sorted(by_hour.values(), key=lambda r: r["hour"]),
        "next_7_days": by_day,
        "by_speciality": [{"speciality": k, "count": v} for k, v in spec.most_common()],
        "recent": [AppointmentOut.model_validate(a).model_dump(mode="json") for a in recent],
    }
