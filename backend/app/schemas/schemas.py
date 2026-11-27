from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, field_serializer


def _hhmm(t: time) -> str:
    return t.strftime("%H:%M")


def _utc(dt: datetime) -> str:
    return dt.isoformat() + "Z" if dt.tzinfo is None else dt.isoformat()


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doctor_id: int
    appointment_date: date
    start_time: time
    end_time: time
    status: str

    @field_serializer("start_time", "end_time")
    def _t(self, v: time) -> str:
        return _hhmm(v)


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_phone: str
    doctor_id: int
    doctor_name: str
    speciality: str
    slot_id: int
    appointment_date: date
    appointment_time: time
    status: str
    created_at: datetime
    updated_at: datetime

    @field_serializer("appointment_time")
    def _t(self, v: time) -> str:
        return _hhmm(v)

    @field_serializer("created_at", "updated_at")
    def _dt(self, v: datetime) -> str:
        return _utc(v)


class DoctorOut(BaseModel):
    id: int
    name: str
    speciality: str
    qualification: str
    experience_years: int
    consultation_fee: int
    available_days: list[str]
    profile_image: str | None
    is_active: bool
    available_slots: int
    slots_today: int
    next_available: str | None  # "YYYY-MM-DD HH:MM"
    status: str  # available | fully_booked


class BookingRequest(BaseModel):
    phone_number: str = Field(min_length=7, max_length=20)
    doctor_id: int
    slot_id: int
    appointment_date: date | None = None
    confirmation: bool = False
    phone_confirmed: bool = False


class CancelRequest(BaseModel):
    phone_number: str = Field(min_length=7, max_length=20)
    confirmation: bool = False
    phone_confirmed: bool = True


class VoiceEndRequest(BaseModel):
    call_id: str
