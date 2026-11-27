import pytest
from sqlalchemy.exc import IntegrityError

from app.models.models import Appointment
from app.services import appointment_service as svc
from app.services import doctor_service, stats_service
from app.services.errors import ServiceError
from tests.conftest import PHONE, first_slot


def book(db, slot, phone=PHONE, **over):
    args = dict(phone_number=phone, doctor_id=slot.doctor_id, slot_id=slot.id, appointment_date=None,
                confirmation=True, phone_confirmed=True)
    args.update(over)
    return svc.book_appointment(db, **args)


def test_1_retrieve_doctors(db):
    docs = doctor_service.list_doctors(db)
    assert len(docs) == 2
    assert {d["speciality"] for d in docs} == {"Cardiology", "Dermatology"}
    assert all(d["available_slots"] == 3 for d in docs)


def test_2_available_slots_never_include_booked(db):
    slot = first_slot(db)
    book(db, slot)
    res = svc.check_availability(db, speciality="heart", appointment_date="tomorrow")
    assert res["found"] is True
    assert slot.id not in {o["slot_id"] for o in res["options"]}
    assert len(res["options"]) <= 3


def test_3_book_available_slot(db):
    slot = first_slot(db)
    appt = book(db, slot)
    assert appt.id and appt.status == "confirmed" and appt.patient_phone == PHONE
    db.refresh(slot)
    assert slot.status == "booked"


def test_4_reject_unavailable_slot(db):
    slot = first_slot(db)
    book(db, slot)
    with pytest.raises(ServiceError) as e:
        book(db, slot, phone="9123456780")
    assert e.value.code == "slot_unavailable"


def test_5_prevent_duplicate_bookings(db):
    slot = first_slot(db)
    first = book(db, slot)
    with pytest.raises(ServiceError):
        book(db, slot)
    # even bypassing the service, the database refuses a second confirmed row for the slot
    db.add(Appointment(patient_id=first.patient_id, doctor_id=slot.doctor_id, slot_id=slot.id,
                       appointment_date=slot.appointment_date, appointment_time=slot.start_time, status="confirmed"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_6_reject_unconfirmed_phone(db):
    with pytest.raises(ServiceError) as e:
        book(db, first_slot(db), phone_confirmed=False)
    assert e.value.code == "phone_not_confirmed"


def test_7_reject_booking_without_approval(db):
    slot = first_slot(db)
    with pytest.raises(ServiceError) as e:
        book(db, slot, confirmation=False)
    assert e.value.code == "confirmation_required"
    db.refresh(slot)
    assert slot.status == "available"


def test_8_appointments_by_phone(db):
    book(db, first_slot(db))
    book(db, first_slot(db, "Dermatology"), phone="9123456780")
    mine = svc.list_appointments(db, "all", PHONE)
    assert len(mine) == 1 and mine[0].patient_phone == PHONE
    assert len(svc.upcoming_for_phone(db, PHONE)) == 1


def test_9_cancel_and_release_slot(db):
    slot = first_slot(db)
    appt = book(db, slot)
    cancelled = svc.cancel_appointment(db, appointment_id=appt.id, phone_number=PHONE, confirmation=True)
    assert cancelled.status == "cancelled"
    db.refresh(slot)
    assert slot.status == "available"
    book(db, slot, phone="9123456780")  # the released slot can be booked again


def test_10_reject_cancel_with_wrong_phone(db):
    appt = book(db, first_slot(db))
    with pytest.raises(ServiceError) as e:
        svc.cancel_appointment(db, appointment_id=appt.id, phone_number="9000000000", confirmation=True)
    assert e.value.code == "phone_mismatch"
    assert svc.get_appointment(db, appt.id).status == "confirmed"


def test_11_reject_cancel_without_approval(db):
    appt = book(db, first_slot(db))
    with pytest.raises(ServiceError) as e:
        svc.cancel_appointment(db, appointment_id=appt.id, phone_number=PHONE, confirmation=False)
    assert e.value.code == "confirmation_required"
    assert svc.get_appointment(db, appt.id).status == "confirmed"


def test_12_dashboard_stats_update(db):
    before = stats_service.dashboard_stats(db)
    assert before["total_appointments"] == 0 and before["total_doctors"] == 2
    appt = book(db, first_slot(db))
    mid = stats_service.dashboard_stats(db)
    assert (mid["total_appointments"], mid["confirmed"], mid["cancelled"]) == (1, 1, 0)
    svc.cancel_appointment(db, appointment_id=appt.id, phone_number=PHONE, confirmation=True)
    after = stats_service.dashboard_stats(db)
    assert (after["total_appointments"], after["confirmed"], after["cancelled"]) == (1, 0, 1)
    assert after["recent"][0]["status"] == "cancelled"


def test_phone_normalisation():
    assert svc.normalize_phone("+91 98765-43210") == "9876543210"
    with pytest.raises(ServiceError):
        svc.normalize_phone("12345")
