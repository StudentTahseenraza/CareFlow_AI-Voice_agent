"""Date/time helpers: local 'now', parsing, and natural spoken formats."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.core.config import get_settings
from app.services.errors import ServiceError

DAY_ABBR = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def now_local() -> datetime:
    return datetime.now(ZoneInfo(get_settings().timezone)).replace(tzinfo=None)


def today_local() -> date:
    return now_local().date()


def weekday_abbr(d: date) -> str:
    return DAY_ABBR[d.weekday()]


def parse_date(value: str | date | None) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    v = value.strip().lower()
    if v == "today":
        return today_local()
    if v == "tomorrow":
        return today_local() + timedelta(days=1)
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ServiceError("invalid_date", "Dates must be in YYYY-MM-DD format.") from None


def is_past(d: date, t: time) -> bool:
    return datetime.combine(d, t) <= now_local()


def spoken_date(d: date) -> str:
    return f"{d.strftime('%A')}, {d.day} {d.strftime('%B')}"


def spoken_time(t: time) -> str:
    hour = t.hour % 12 or 12
    suffix = "AM" if t.hour < 12 else "PM"
    return f"{hour}:{t.minute:02d} {suffix}"


def spoken_digits(phone: str) -> str:
    return ", ".join(phone)
