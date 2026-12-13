
from datetime import datetime, timezone

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


# --------------------------------------------------
# USER MODEL
# --------------------------------------------------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="participant")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# --------------------------------------------------
# EVENT MODEL
# --------------------------------------------------

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, default="")
    location = db.Column(db.String(160), nullable=False)
    event_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default="upcoming", nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    sessions = db.relationship(
        "WorkshopSession",
        backref="event",
        cascade="all, delete-orphan"
    )


# --------------------------------------------------
# WORKSHOP SESSION MODEL
# --------------------------------------------------

class WorkshopSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer,
        db.ForeignKey("event.id"),
        nullable=False,
        index=True
    )
    title = db.Column(db.String(140), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False)
    ends_at = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=30)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    checkins = db.relationship(
        "Checkin",
        backref="session",
        cascade="all, delete-orphan"
    )

    registrations = db.relationship(
        "SessionRegistration",
        back_populates="session",
        cascade="all, delete-orphan"
    )

    @property
    def attendance_count(self):
        return len(self.checkins)

    @property
    def seats_left(self):
        return max(0, self.capacity - self.attendance_count)

    @property
    def registration_count(self):
        return len(self.registrations)

    @property
    def registration_seats_left(self):
        return max(0, self.capacity - self.registration_count)


# --------------------------------------------------
# PARTICIPANT MODEL
# --------------------------------------------------

class Participant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        unique=True,
        nullable=False
    )
    participant_code = db.Column(
        db.String(16),
        unique=True,
        nullable=False,
        index=True
    )
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship(
        "User",
        backref=db.backref("participant_profile", uselist=False)
    )

    registrations = db.relationship(
        "SessionRegistration",
        back_populates="participant",
        cascade="all, delete-orphan"
    )


# --------------------------------------------------
# SESSION REGISTRATION MODEL
# --------------------------------------------------

class SessionRegistration(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    session_id = db.Column(
        db.Integer,
        db.ForeignKey("workshop_session.id"),
        nullable=False,
        index=True
    )

    participant_id = db.Column(
        db.Integer,
        db.ForeignKey("participant.id"),
        nullable=False,
        index=True
    )

    registered_at = db.Column(
        db.DateTime,
        default=utcnow,
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "session_id",
            "participant_id",
            name="uq_session_registration"
        ),
    )

    session = db.relationship(
        "WorkshopSession",
        back_populates="registrations"
    )

    participant = db.relationship(
        "Participant",
        back_populates="registrations"
    )


# --------------------------------------------------
# CHECK-IN MODEL
# --------------------------------------------------

class Checkin(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    session_id = db.Column(
        db.Integer,
        db.ForeignKey("workshop_session.id"),
        nullable=False,
        index=True
    )

    participant_id = db.Column(
        db.Integer,
        db.ForeignKey("participant.id"),
        nullable=False
    )

    checked_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    checked_at = db.Column(
        db.DateTime,
        default=utcnow,
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "session_id",
            "participant_id",
            name="uq_session_participant"
        ),
    )

    participant = db.relationship("Participant")

    checker = db.relationship(
        "User",
        foreign_keys=[checked_by]
    )


# --------------------------------------------------
# AUDIT ENTRY MODEL
# --------------------------------------------------

class AuditEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    actor_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(50), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)

    old_state = db.Column(db.Text, default="")
    new_state = db.Column(db.Text, default="")

    result = db.Column(db.String(30), nullable=False)
    detail = db.Column(db.String(255), default="")
    ip_address = db.Column(db.String(48), default="")

    created_at = db.Column(
        db.DateTime,
        default=utcnow,
        nullable=False
    )

    actor = db.relationship("User")
