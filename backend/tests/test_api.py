from tests.conftest import PHONE


def _slot(client, doctor_id=1):
    return client.get(f"/api/doctors/{doctor_id}/slots").json()[0]


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_doctors_and_slots(client):
    assert len(client.get("/api/doctors").json()) == 2
    assert len(client.get("/api/doctors?speciality=Cardiology").json()) == 1
    assert client.get("/api/doctors/999").status_code == 404
    assert len(client.get("/api/doctors/1/slots").json()) == 3


def test_book_then_duplicate_then_cancel(client):
    slot = _slot(client)
    body = {"phone_number": PHONE, "doctor_id": 1, "slot_id": slot["id"], "confirmation": True, "phone_confirmed": True}
    r = client.post("/api/appointments", json=body)
    assert r.status_code == 201
    appt = r.json()
    assert client.post("/api/appointments", json=body).status_code == 409

    assert client.get("/api/appointments?filter=upcoming").json()[0]["id"] == appt["id"]
    stats = client.get("/api/dashboard/stats").json()
    assert stats["confirmed"] == 1

    bad = client.post(f"/api/appointments/{appt['id']}/cancel", json={"phone_number": "9000000000", "confirmation": True})
    assert bad.status_code == 403
    ok = client.post(f"/api/appointments/{appt['id']}/cancel", json={"phone_number": PHONE, "confirmation": True})
    assert ok.status_code == 200 and ok.json()["status"] == "cancelled"
    assert client.get("/api/dashboard/stats").json()["cancelled"] == 1


def test_booking_guards_return_400(client):
    slot = _slot(client)
    base = {"phone_number": PHONE, "doctor_id": 1, "slot_id": slot["id"]}
    assert client.post("/api/appointments", json={**base, "confirmation": True}).status_code == 400
    assert client.post("/api/appointments", json={**base, "phone_confirmed": True}).status_code == 400
