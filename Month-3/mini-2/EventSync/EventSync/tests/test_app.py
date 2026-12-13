import pytest
from app import create_app
from models import db, User, Event, WorkshopSession, Participant, Checkin
from datetime import date, datetime, timedelta

@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
        organizer = User(full_name="Organizer", email="org@test.local", role="organizer")
        organizer.set_password("Password123")
        checker = User(full_name="Checker", email="check@test.local", role="checker")
        checker.set_password("Password123")
        participant_user = User(full_name="Participant", email="person@test.local", role="participant")
        participant_user.set_password("Password123")
        db.session.add_all([organizer, checker, participant_user])
        db.session.flush()
        participant = Participant(user_id=participant_user.id, participant_code="EVT-TEST1234")
        event = Event(title="Test Workshop", location="Lab 1", event_date=date.today(), created_by=organizer.id)
        db.session.add_all([participant, event])
        db.session.flush()
        session = WorkshopSession(event_id=event.id, title="Test Session",
            starts_at=datetime.now(), ends_at=datetime.now()+timedelta(hours=2), capacity=1)
        db.session.add(session)
        db.session.commit()
    yield app
    with app.app_context():
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

def login(client, email):
    return client.post("/login", data={"email": email, "password": "Password123"}, follow_redirects=True)

def test_checker_can_check_in_once(client):
    login(client, "check@test.local")
    first = client.post("/check-in", data={"session_id": 1, "participant_code": "EVT-TEST1234"})
    assert b"Check-in successful" in first.data
    second = client.post("/check-in", data={"session_id": 1, "participant_code": "EVT-TEST1234"})
    assert b"Duplicate check-in blocked" in second.data

def test_participant_cannot_access_checker_page(client):
    login(client, "person@test.local")
    response = client.get("/check-in")
    assert response.status_code == 403

def test_live_summary_returns_attendance(client):
    login(client, "org@test.local")
    response = client.get("/api/live-summary")
    assert response.status_code == 200
    assert response.json["sessions"][0]["capacity"] == 1
