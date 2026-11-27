"""The voice agent's tools must enforce the same safety rules as the API."""
import asyncio

import pytest

from app.tools.appointment_tools import AppointmentTools
from app.voice.session import CallSession
from tests.conftest import PHONE


@pytest.fixture
def tools(session_factory):
    return AppointmentTools(CallSession(call_id="t1"), session_factory)


def run(tools, name, **args):
    return asyncio.run(tools.dispatch(name, args))


def identify(tools):
    assert run(tools, "set_phone_number", phone_number="98765 43210")["success"]
    # confirming before the patient answered is refused
    assert run(tools, "confirm_phone_number", confirmed=True)["error_code"] == "patient_has_not_answered"
    tools.s.user_turns += 1
    assert run(tools, "confirm_phone_number", confirmed=True)["success"]


def test_booking_blocked_until_phone_confirmed(tools):
    opts = run(tools, "check_doctor_availability", speciality="Cardiology")["options"]
    r = run(tools, "book_appointment", phone_number=PHONE, doctor_id=opts[0]["doctor_id"],
            slot_id=opts[0]["slot_id"], appointment_date=opts[0]["appointment_date"], confirmation=True)
    assert r["success"] is False and r["error_code"] == "phone_not_confirmed"


def test_full_booking_flow_and_confirmation_gate(tools):
    identify(tools)
    o = run(tools, "check_doctor_availability", speciality="Cardiology", appointment_date="tomorrow")["options"][0]
    args = dict(phone_number=PHONE, doctor_id=o["doctor_id"], slot_id=o["slot_id"], appointment_date=o["appointment_date"])

    assert run(tools, "book_appointment", **args, confirmation=True)["error_code"] == "confirmation_required"
    assert run(tools, "book_appointment", **args, confirmation=False)["status"] == "needs_confirmation"
    assert run(tools, "book_appointment", **args, confirmation=True)["error_code"] == "patient_has_not_answered"
    tools.s.user_turns += 1
    done = run(tools, "book_appointment", **args, confirmation=True)
    assert done["success"] is True and done["appointment_id"]


def test_cannot_book_unoffered_slot(tools):
    identify(tools)
    r = run(tools, "book_appointment", phone_number=PHONE, doctor_id=1, slot_id=1, confirmation=False)
    assert r["error_code"] == "slot_not_offered"


def test_cancel_flow(tools):
    identify(tools)
    o = run(tools, "check_doctor_availability", speciality="Cardiology")["options"][0]
    a = dict(phone_number=PHONE, doctor_id=o["doctor_id"], slot_id=o["slot_id"], appointment_date=o["appointment_date"])
    run(tools, "book_appointment", **a, confirmation=False)
    tools.s.user_turns += 1
    appt_id = run(tools, "book_appointment", **a, confirmation=True)["appointment_id"]

    listing = run(tools, "cancel_appointment", phone_number=PHONE, confirmation=False)
    assert listing["status"] == "needs_confirmation"  # single appointment is preselected
    assert run(tools, "cancel_appointment", phone_number=PHONE, appointment_id=appt_id,
               confirmation=True)["error_code"] == "patient_has_not_answered"
    tools.s.user_turns += 1
    res = run(tools, "cancel_appointment", phone_number=PHONE, appointment_id=appt_id, confirmation=True)
    assert res["success"] is True and res["status"] == "cancelled"
