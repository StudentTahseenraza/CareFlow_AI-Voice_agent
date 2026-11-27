from datetime import time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.ratelimit import limiter
from app.database.session import Base, get_db
from app.main import app
from app.models import models
from app.models.models import AppointmentSlot, Doctor
from app.services.timeutil import today_local


@pytest.fixture
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    tomorrow = today_local() + timedelta(days=1)
    with Session() as db:
        docs = [
            Doctor(name="Dr. Test Heart", speciality="Cardiology", qualification="MD", experience_years=10,
                   consultation_fee=1000, available_days="Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
            Doctor(name="Dr. Test Skin", speciality="Dermatology", qualification="MD", experience_years=5,
                   consultation_fee=700, available_days="Mon,Tue,Wed,Thu,Fri,Sat,Sun"),
        ]
        db.add_all(docs)
        db.flush()
        for d in docs:
            for start, end in [(time(10, 0), time(10, 30)), (time(10, 30), time(11, 0)), (time(11, 0), time(11, 30))]:
                db.add(AppointmentSlot(doctor_id=d.id, appointment_date=tomorrow, start_time=start, end_time=end))
        db.commit()
    yield Session


@pytest.fixture
def db(session_factory):
    with session_factory() as s:
        yield s


@pytest.fixture
def client(session_factory):
    def override():
        with session_factory() as s:
            yield s

    app.dependency_overrides[get_db] = override
    limiter.reset()
    yield TestClient(app)  # no `with`: skip the real-DB startup hook
    app.dependency_overrides.clear()


PHONE = "9876543210"


def first_slot(db, speciality="Cardiology"):
    from sqlalchemy import select

    return db.scalars(
        select(AppointmentSlot).join(Doctor).where(Doctor.speciality == speciality, AppointmentSlot.status == "available")
        .order_by(AppointmentSlot.start_time)
    ).unique().first()
