
import os
import secrets
import string
import csv
from io import StringIO
from datetime import datetime, date
from functools import wraps

from flask import (
    Flask, render_template, redirect, url_for, flash,
    request, jsonify, abort, Response
)

from flask_login import (
    LoginManager, login_user, logout_user,
    login_required, current_user
)

from flask_wtf.csrf import CSRFProtect
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from config import Config

from models import (
    db, User, Event, WorkshopSession, Participant,
    Checkin, AuditEntry, SessionRegistration
)


def create_app(test_config=None):

    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    CSRFProtect(app)

    login_manager = LoginManager(app)
    login_manager.login_view = "login"
    login_manager.login_message = "Please sign in to continue."

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # ---------------- AUDIT LOG ----------------

    def audit(
        action,
        entity_type,
        entity_id=None,
        result="accepted",
        detail="",
        old_state="",
        new_state=""
    ):
        entry = AuditEntry(
            actor_id=current_user.id if current_user.is_authenticated else None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            result=result,
            detail=detail[:255],
            old_state=str(old_state)[:2000],
            new_state=str(new_state)[:2000],
            ip_address=request.headers.get(
                "X-Forwarded-For",
                request.remote_addr or ""
            )[:48]
        )

        db.session.add(entry)

    # ---------------- ROLE ACCESS ----------------

    def roles_required(*roles):

        def decorator(fn):

            @wraps(fn)
            @login_required
            def wrapped(*args, **kwargs):

                if current_user.role not in roles:
                    abort(403)

                return fn(*args, **kwargs)

            return wrapped

        return decorator

    # ---------------- GLOBAL VARIABLES ----------------

    @app.context_processor
    def inject_globals():
        return {
            "now": datetime.now,
            "app_name": "EventSync"
        }

    # ---------------- HOME ----------------

    @app.route("/")
    def index():

        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))

        return render_template("landing.html")

    # ---------------- USER REGISTRATION ----------------

    @app.route("/register", methods=["GET", "POST"])
    def register():

        if request.method == "POST":

            name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if (
                not name
                or len(name) > 100
                or "@" not in email
                or len(password) < 8
            ):
                flash(
                    "Enter a valid name/email and a password of at least 8 characters.",
                    "danger"
                )
                return render_template("register.html")

            if User.query.filter_by(email=email).first():
                flash(
                    "An account with that email already exists.",
                    "warning"
                )
                return render_template("register.html")

            user = User(
                full_name=name,
                email=email,
                role="participant"
            )

            user.set_password(password)
            db.session.add(user)
            db.session.flush()

            alphabet = string.ascii_uppercase + string.digits

            code = "EVT-" + "".join(
                secrets.choice(alphabet) for _ in range(8)
            )

            while Participant.query.filter_by(
                participant_code=code
            ).first():
                code = "EVT-" + "".join(
                    secrets.choice(alphabet) for _ in range(8)
                )

            db.session.add(
                Participant(
                    user_id=user.id,
                    participant_code=code
                )
            )

            audit(
                "participant_registered",
                "user",
                user.id,
                detail="Self-service participant registration"
            )

            db.session.commit()
            login_user(user)

            flash(
                f"Registration successful. Your participant code is {code}. Keep it safe.",
                "success"
            )

            return redirect(url_for("dashboard"))

        return render_template("register.html")

    # ---------------- LOGIN ----------------

    @app.route("/login", methods=["GET", "POST"])
    def login():

        if request.method == "POST":

            email = request.form.get("email", "").strip().lower()

            user = User.query.filter_by(email=email).first()

            if (
                user
                and user.is_active
                and user.check_password(request.form.get("password", ""))
            ):
                login_user(user)

                flash("Welcome back!", "success")

                return redirect(
                    request.args.get("next")
                    or url_for("dashboard")
                )

            flash(
                "Invalid credentials or inactive account.",
                "danger"
            )

            audit(
                "login_failed",
                "user",
                result="rejected",
                detail=f"Failed login for {email[:120]}"
            )

            db.session.commit()

        return render_template("login.html")

    # ---------------- LOGOUT ----------------

    @app.post("/logout")
    @login_required
    def logout():

        logout_user()

        flash("You have been signed out.", "info")

        return redirect(url_for("index"))

    # ---------------- DASHBOARD ----------------

    @app.route("/dashboard")
    @login_required
    def dashboard():

        events = Event.query.order_by(
            Event.event_date.desc()
        ).limit(6).all()

        sessions = WorkshopSession.query.order_by(
            WorkshopSession.starts_at.desc()
        ).limit(8).all()

        total_checkins = Checkin.query.count()

        active_sessions = WorkshopSession.query.filter_by(
            is_active=True
        ).count()

        recent = AuditEntry.query.order_by(
            AuditEntry.created_at.desc()
        ).limit(6).all()

        participant = Participant.query.filter_by(
            user_id=current_user.id
        ).first()

        return render_template(
            "dashboard.html",
            events=events,
            sessions=sessions,
            total_checkins=total_checkins,
            active_sessions=active_sessions,
            recent=recent,
            participant=participant
        )

    # ---------------- EVENTS ----------------

    @app.route("/events")
    @login_required
    def events():

        q = request.args.get("q", "").strip()
        status = request.args.get("status", "")

        query = Event.query

        if q:
            query = query.filter(
                Event.title.ilike(f"%{q}%")
            )

        if status in (
            "upcoming", "active", "completed", "cancelled"
        ):
            query = query.filter_by(status=status)

        return render_template(
            "events.html",
            events=query.order_by(Event.event_date.desc()).all(),
            q=q,
            status=status
        )

    # ---------------- CREATE EVENT ----------------

    @app.route("/events/new", methods=["GET", "POST"])
    @roles_required("organizer")
    def event_new():

        if request.method == "POST":

            title = request.form.get("title", "").strip()
            location = request.form.get("location", "").strip()

            try:
                event_date = date.fromisoformat(
                    request.form.get("event_date", "")
                )
            except ValueError:
                event_date = None

            if not title or not location or not event_date:

                flash(
                    "Title, location and a valid event date are required.",
                    "danger"
                )

            else:

                event = Event(
                    title=title,
                    description=request.form.get("description", "").strip(),
                    location=location,
                    event_date=event_date,
                    status=request.form.get("status", "upcoming"),
                    created_by=current_user.id
                )

                db.session.add(event)
                db.session.flush()

                audit(
                    "event_created",
                    "event",
                    event.id,
                    new_state=title
                )

                db.session.commit()

                flash("Event created successfully.", "success")

                return redirect(url_for("events"))

        return render_template("event_form.html", event=None)

    # ---------------- EDIT EVENT ----------------

    @app.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
    @roles_required("organizer")
    def event_edit(event_id):

        event = db.get_or_404(Event, event_id)

        if request.method == "POST":

            old = event.title

            event.title = request.form.get("title", "").strip()
            event.description = request.form.get("description", "").strip()
            event.location = request.form.get("location", "").strip()

            try:
                event.event_date = date.fromisoformat(
                    request.form.get("event_date", "")
                )
            except ValueError:
                flash("Please enter a valid date.", "danger")
                return render_template("event_form.html", event=event)

            event.status = request.form.get("status", "upcoming")

            if not event.title or not event.location:
                flash("Title and location are required.", "danger")
                return render_template("event_form.html", event=event)

            audit(
                "event_updated",
                "event",
                event.id,
                old_state=old,
                new_state=event.title
            )

            db.session.commit()

            flash("Event updated.", "success")

            return redirect(url_for("events"))

        return render_template("event_form.html", event=event)

    # ---------------- SESSIONS LIST ----------------

    @app.route("/sessions")
    @login_required
    def sessions():

        event_id = request.args.get("event_id", type=int)

        query = WorkshopSession.query

        if event_id:
            query = query.filter_by(event_id=event_id)

        sessions_list = query.order_by(
            WorkshopSession.starts_at.desc()
        ).all()

        registered_session_ids = set()

        if current_user.role == "participant":

            participant = Participant.query.filter_by(
                user_id=current_user.id
            ).first()

            if participant:

                registrations = SessionRegistration.query.filter_by(
                    participant_id=participant.id
                ).all()

                registered_session_ids = {
                    registration.session_id
                    for registration in registrations
                }

        return render_template(
            "sessions.html",
            sessions=sessions_list,
            events=Event.query.order_by(Event.title).all(),
            selected_event=event_id,
            registered_session_ids=registered_session_ids
        )

    # ---------------- CREATE SESSION ----------------

    @app.route("/sessions/new", methods=["GET", "POST"])
    @roles_required("organizer")
    def session_new():

        events_list = Event.query.order_by(
            Event.event_date.desc()
        ).all()

        if request.method == "POST":

            try:
                start = datetime.fromisoformat(
                    request.form.get("starts_at", "")
                )

                end = datetime.fromisoformat(
                    request.form.get("ends_at", "")
                )

                capacity = int(request.form.get("capacity", "0"))
                event_id = int(request.form.get("event_id", "0"))

            except (ValueError, TypeError):

                flash(
                    "Enter valid dates, capacity and event.",
                    "danger"
                )

                return render_template(
                    "session_form.html",
                    events=events_list
                )

            title = request.form.get("title", "").strip()

            if (
                not title
                or end <= start
                or capacity < 1
                or capacity > 5000
                or not db.session.get(Event, event_id)
            ):
                flash(
                    "Check the session details. End time must follow start time; capacity must be 1-5000.",
                    "danger"
                )

            else:

                session = WorkshopSession(
                    event_id=event_id,
                    title=title,
                    starts_at=start,
                    ends_at=end,
                    capacity=capacity
                )

                db.session.add(session)
                db.session.flush()

                audit(
                    "session_created",
                    "session",
                    session.id,
                    new_state=title
                )

                db.session.commit()

                flash("Session created.", "success")

                return redirect(url_for("sessions"))

        return render_template(
            "session_form.html",
            events=events_list
        )

    # ---------------- SESSION REGISTRATION ----------------

    @app.post("/sessions/<int:session_id>/register")
    @roles_required("participant")
    def session_register(session_id):

        session = db.get_or_404(WorkshopSession, session_id)

        participant = Participant.query.filter_by(
            user_id=current_user.id,
            is_active=True
        ).first()

        if not participant:
            flash(
                "Your participant account is inactive or unavailable.",
                "danger"
            )
            return redirect(url_for("sessions"))

        if not session.is_active:
            flash("This session is currently paused.", "warning")
            return redirect(url_for("sessions"))

        if session.starts_at <= datetime.now():
            flash(
                "Registration is closed because this session has already started.",
                "warning"
            )
            return redirect(url_for("sessions"))

        insert_sql = text("""
            INSERT INTO session_registration
                (session_id, participant_id, registered_at)
            SELECT :sid, :pid, CURRENT_TIMESTAMP
            WHERE
                (SELECT COUNT(*) FROM session_registration
                 WHERE session_id = :sid) < :capacity
                AND NOT EXISTS (
                    SELECT 1 FROM session_registration
                    WHERE session_id = :sid
                    AND participant_id = :pid
                )
        """)

        try:

            outcome = db.session.execute(
                insert_sql,
                {
                    "sid": session.id,
                    "pid": participant.id,
                    "capacity": session.capacity
                }
            )

            if outcome.rowcount == 1:

                audit(
                    "session_registration_created",
                    "session_registration",
                    session.id,
                    detail=(
                        f"{current_user.full_name} registered for "
                        f"{session.title}"
                    )
                )

                db.session.commit()

                flash(
                    f"Successfully registered for {session.title}.",
                    "success"
                )

            else:

                existing = SessionRegistration.query.filter_by(
                    session_id=session.id,
                    participant_id=participant.id
                ).first()

                message = (
                    "You are already registered for this session."
                    if existing
                    else "Sorry, this session is full."
                )

                audit(
                    "session_registration_attempt",
                    "session_registration",
                    session.id,
                    result="rejected",
                    detail=message
                )

                db.session.commit()
                flash(message, "warning")

        except IntegrityError:

            db.session.rollback()

            audit(
                "session_registration_attempt",
                "session_registration",
                session.id,
                result="rejected",
                detail="Duplicate registration prevented by database constraint"
            )

            db.session.commit()

            flash(
                "You are already registered for this session.",
                "warning"
            )

        return redirect(url_for("sessions"))

    # ---------------- MY REGISTRATIONS ----------------

    @app.route("/my-registrations")
    @roles_required("participant")
    def my_registrations():

        participant = Participant.query.filter_by(
            user_id=current_user.id
        ).first()

        registrations = []

        if participant:

            registrations = SessionRegistration.query.filter_by(
                participant_id=participant.id
            ).order_by(
                SessionRegistration.registered_at.desc()
            ).all()

        return render_template(
            "my_registrations.html",
            registrations=registrations
        )

    # ---------------- PAUSE / ACTIVATE SESSION ----------------

    @app.post("/sessions/<int:session_id>/toggle")
    @roles_required("organizer")
    def session_toggle(session_id):

        session = db.get_or_404(WorkshopSession, session_id)

        old = session.is_active
        session.is_active = not session.is_active

        audit(
            "session_status_changed",
            "session",
            session.id,
            old_state=old,
            new_state=session.is_active
        )

        db.session.commit()

        flash("Session status updated.", "success")

        return redirect(url_for("sessions"))

    # ---------------- LIVE CHECK-IN ----------------

    @app.route("/check-in", methods=["GET", "POST"])
    @roles_required("checker", "organizer")
    def checkin():

        sessions_list = WorkshopSession.query.filter_by(
            is_active=True
        ).order_by(WorkshopSession.starts_at).all()

        result = None

        if request.method == "POST":

            session_id = request.form.get("session_id", type=int)
            code = request.form.get("participant_code", "").strip().upper()

            session = (
                db.session.get(WorkshopSession, session_id)
                if session_id else None
            )

            participant = Participant.query.filter_by(
                participant_code=code,
                is_active=True
            ).first()

            if not session or not session.is_active:

                result = (
                    "rejected",
                    "This session is unavailable or inactive."
                )

                audit(
                    "checkin_attempt",
                    "checkin",
                    result="rejected",
                    detail="Inactive or invalid session"
                )

            elif not participant:

                result = (
                    "rejected",
                    "Participant code is invalid or revoked."
                )

                audit(
                    "checkin_attempt",
                    "checkin",
                    session.id,
                    "rejected",
                    "Invalid/revoked participant code"
                )

            else:

                insert_sql = text("""
                    INSERT INTO checkin
                        (session_id, participant_id, checked_by, checked_at)
                    SELECT :sid, :pid, :uid, CURRENT_TIMESTAMP
                    WHERE
                        (SELECT COUNT(*) FROM checkin
                         WHERE session_id = :sid) < :capacity
                        AND NOT EXISTS (
                            SELECT 1 FROM checkin
                            WHERE session_id = :sid
                            AND participant_id = :pid
                        )
                """)

                try:

                    outcome = db.session.execute(
                        insert_sql,
                        {
                            "sid": session.id,
                            "pid": participant.id,
                            "uid": current_user.id,
                            "capacity": session.capacity
                        }
                    )

                    if outcome.rowcount == 1:

                        audit(
                            "checkin_accepted",
                            "checkin",
                            session.id,
                            "accepted",
                            f"{participant.participant_code} checked into {session.title}"
                        )

                        db.session.commit()

                        result = (
                            "accepted",
                            f"Check-in successful for {participant.user.full_name}."
                        )

                    else:

                        existing = Checkin.query.filter_by(
                            session_id=session.id,
                            participant_id=participant.id
                        ).first()

                        message = (
                            "Duplicate check-in blocked. This participant is already counted."
                            if existing
                            else "Session is full. No attendance count was changed."
                        )

                        audit(
                            "checkin_attempt",
                            "checkin",
                            session.id,
                            "rejected",
                            message
                        )

                        db.session.commit()
                        result = ("rejected", message)

                except IntegrityError:

                    db.session.rollback()

                    audit(
                        "checkin_attempt",
                        "checkin",
                        session.id,
                        "rejected",
                        "Concurrent duplicate prevented by database constraint"
                    )

                    db.session.commit()

                    result = (
                        "rejected",
                        "Another request completed this check-in first. Refresh and verify."
                    )

        return render_template(
            "checkin.html",
            sessions=sessions_list,
            result=result
        )

    # ---------------- ATTENDANCE REPORT ----------------

    @app.route("/attendance")
    @roles_required("organizer")
    def attendance_report():

        records = Checkin.query.order_by(
            Checkin.checked_at.desc()
        ).all()

        total_attendance = len(records)

        event_stats = {}
        session_stats = {}

        for record in records:

            event_name = record.session.event.title
            session_name = record.session.title

            event_stats[event_name] = (
                event_stats.get(event_name, 0) + 1
            )

            key = (event_name, session_name)

            session_stats[key] = (
                session_stats.get(key, 0) + 1
            )

        return render_template(
            "attendance.html",
            records=records,
            total_attendance=total_attendance,
            event_stats=event_stats,
            session_stats=session_stats
        )

    # ---------------- ATTENDANCE CSV EXPORT ----------------

    @app.route("/attendance/export")
    @roles_required("organizer")
    def export_attendance():

        records = Checkin.query.order_by(
            Checkin.checked_at.desc()
        ).all()

        output = StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Participant Name",
            "Email",
            "Participant Code",
            "Event",
            "Session",
            "Checked By",
            "Check-in Date"
        ])

        for record in records:

            writer.writerow([
                record.participant.user.full_name,
                record.participant.user.email,
                record.participant.participant_code,
                record.session.event.title,
                record.session.title,
                record.checker.full_name if record.checker else "Unknown",
                record.checked_at.strftime("%d-%m-%Y %I:%M %p")
            ])

        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                    "attachment; filename=EventSync_Attendance_Report.csv"
            }
        )

    # ---------------- ORGANIZER ANALYTICS ----------------

    @app.route("/analytics")
    @roles_required("organizer")
    def analytics():

        # Get selected event from dropdown.
        # If no event is selected, show all events.

        selected_event = request.args.get(
            "event_id",
            default=None,
            type=int
        )

        events = Event.query.order_by(
            Event.event_date
        ).all()

        selected_event_obj = None

        if selected_event is not None:

            selected_event_obj = db.session.get(
                Event,
                selected_event
            )

            # Ignore invalid event IDs.
            if selected_event_obj is None:
                selected_event = None

        # Total number of events in the system.

        total_events = Event.query.count()

        # ---------------- REGISTRATION STATISTICS ----------------

        registration_query = SessionRegistration.query.join(
            WorkshopSession,
            SessionRegistration.session_id == WorkshopSession.id
        )

        if selected_event is not None:

            registration_query = registration_query.filter(
                WorkshopSession.event_id == selected_event
            )

        total_registrations = registration_query.count()

        # ---------------- ATTENDANCE STATISTICS ----------------

        attendance_query = Checkin.query.join(
            WorkshopSession,
            Checkin.session_id == WorkshopSession.id
        )

        if selected_event is not None:

            attendance_query = attendance_query.filter(
                WorkshopSession.event_id == selected_event
            )

        total_attendance = attendance_query.count()

        # ---------------- REGISTERED ATTENDANCE ----------------

        registered_attendance_query = (
            db.session.query(Checkin.id)
            .join(
                WorkshopSession,
                Checkin.session_id == WorkshopSession.id
            )
            .join(
                SessionRegistration,
                (Checkin.session_id == SessionRegistration.session_id)
                & (Checkin.participant_id == SessionRegistration.participant_id)
            )
        )

        if selected_event is not None:

            registered_attendance_query = (
                registered_attendance_query.filter(
                    WorkshopSession.event_id == selected_event
                )
            )

        registered_attendance = registered_attendance_query.count()

        # ---------------- ATTENDANCE RATE ----------------

        attendance_rate = (
            round(
                registered_attendance / total_registrations * 100,
                1
            )
            if total_registrations > 0 else 0
        )

        not_attended = max(
            0,
            total_registrations - registered_attendance
        )

        # ---------------- EVENT-WISE ATTENDANCE ----------------

        if selected_event is not None:

            events_list = [selected_event_obj]

        else:

            events_list = events

        event_labels = []
        event_attendance = []

        for event in events_list:

            count = (
                Checkin.query
                .join(
                    WorkshopSession,
                    Checkin.session_id == WorkshopSession.id
                )
                .filter(
                    WorkshopSession.event_id == event.id
                )
                .count()
            )

            event_labels.append(event.title)
            event_attendance.append(count)

        # ---------------- SESSION-WISE ATTENDANCE ----------------

        sessions_query = WorkshopSession.query

        if selected_event is not None:

            sessions_query = sessions_query.filter_by(
                event_id=selected_event
            )

        sessions_list = sessions_query.order_by(
            WorkshopSession.starts_at
        ).all()

        session_labels = []
        session_attendance = []

        for session in sessions_list:

            count = Checkin.query.filter_by(
                session_id=session.id
            ).count()

            session_labels.append(session.title)
            session_attendance.append(count)

        # ---------------- MONTHLY ATTENDANCE ----------------

        monthly_records_query = (
            Checkin.query
            .join(
                WorkshopSession,
                Checkin.session_id == WorkshopSession.id
            )
        )

        if selected_event is not None:

            monthly_records_query = (
                monthly_records_query.filter(
                    WorkshopSession.event_id == selected_event
                )
            )

        records = monthly_records_query.order_by(
            Checkin.checked_at
        ).all()

        monthly_data = {}

        for record in records:

            month = record.checked_at.strftime("%b %Y")

            monthly_data[month] = (
                monthly_data.get(month, 0) + 1
            )

        monthly_labels = list(monthly_data.keys())
        monthly_attendance = list(monthly_data.values())

        # ---------------- SEND DATA TO TEMPLATE ----------------

        return render_template(
            "analytics.html",

            events=events,
            selected_event=selected_event,

            total_events=total_events,
            total_registrations=total_registrations,
            total_attendance=total_attendance,

            registered_attendance=registered_attendance,
            attendance_rate=attendance_rate,
            not_attended=not_attended,

            event_labels=event_labels,
            event_attendance=event_attendance,

            session_labels=session_labels,
            session_attendance=session_attendance,

            monthly_labels=monthly_labels,
            monthly_attendance=monthly_attendance
        )

    # ---------------- LIVE SUMMARY API ----------------

    @app.route("/api/live-summary")
    @login_required
    def live_summary():

        sessions_data = []

        for s in WorkshopSession.query.filter_by(
            is_active=True
        ).order_by(WorkshopSession.starts_at).all():

            count = Checkin.query.filter_by(
                session_id=s.id
            ).count()

            sessions_data.append({
                "id": s.id,
                "title": s.title,
                "event": s.event.title,
                "count": count,
                "capacity": s.capacity,
                "remaining": max(0, s.capacity - count)
            })

        latest = AuditEntry.query.order_by(
            AuditEntry.created_at.desc()
        ).first()

        return jsonify({
            "sessions": sessions_data,
            "total_checkins": Checkin.query.count(),
            "last_updated": (
                latest.created_at.isoformat() + "Z"
                if latest else None
            ),
            "server_time": datetime.utcnow().isoformat() + "Z"
        })

    # ---------------- PARTICIPANTS ----------------

    @app.route("/participants")
    @roles_required("organizer")
    def participants():

        q = request.args.get("q", "").strip()

        query = Participant.query.join(User)

        if q:

            query = query.filter(
                (User.full_name.ilike(f"%{q}%"))
                | (Participant.participant_code.ilike(f"%{q}%"))
                | (User.email.ilike(f"%{q}%"))
            )

        people = query.order_by(
            Participant.created_at.desc()
        ).all()

        return render_template(
            "participants.html",
            people=people,
            q=q
        )

    # ---------------- PARTICIPANT STATUS ----------------

    @app.post("/participants/<int:participant_id>/toggle")
    @roles_required("organizer")
    def participant_toggle(participant_id):

        person = db.get_or_404(Participant, participant_id)

        old = person.is_active
        person.is_active = not person.is_active

        audit(
            "participant_code_status_changed",
            "participant",
            person.id,
            old_state=old,
            new_state=person.is_active,
            detail=f"Participant code {person.participant_code}"
        )

        db.session.commit()

        flash("Participant code status updated.", "success")

        return redirect(url_for("participants"))

    # ---------------- AUDIT HISTORY ----------------

    @app.route("/audit")
    @roles_required("organizer")
    def audit_log():

        action = request.args.get("action", "").strip()

        query = AuditEntry.query

        if action:
            query = query.filter(
                AuditEntry.action.ilike(f"%{action}%")
            )

        entries = query.order_by(
            AuditEntry.created_at.desc()
        ).limit(250).all()

        return render_template(
            "audit.html",
            entries=entries,
            action=action
        )

    # ---------------- PROFILE ----------------

    @app.route("/profile")
    @login_required
    def profile():

        participant = Participant.query.filter_by(
            user_id=current_user.id
        ).first()

        return render_template(
            "profile.html",
            participant=participant
        )

    # ---------------- ERROR HANDLERS ----------------

    @app.errorhandler(403)
    def forbidden(_):

        return render_template(
            "error.html",
            code=403,
            message="You do not have permission to access this page."
        ), 403

    @app.errorhandler(404)
    def not_found(_):

        return render_template(
            "error.html",
            code=404,
            message="The page or record you requested was not found."
        ), 404

    # ---------------- DEMO DATA ----------------

    @app.cli.command("seed-demo")
    def seed_demo():
        """Create reproducible demo users and example workshop data."""

        if User.query.first():
            print("Database already contains users. Seed skipped.")
            return

        organizer = User(
            full_name="Ava Organizer",
            email="organizer@eventsync.demo",
            role="organizer"
        )

        checker = User(
            full_name="Noah Checker",
            email="checker@eventsync.demo",
            role="checker"
        )

        participant_user = User(
            full_name="Mia Participant",
            email="participant@eventsync.demo",
            role="participant"
        )

        for u in (organizer, checker, participant_user):
            u.set_password("Demo@12345")
            db.session.add(u)

        db.session.flush()

        db.session.add(
            Participant(
                user_id=participant_user.id,
                participant_code="EVT-DEMO2026"
            )
        )

        event = Event(
            title="Future Skills Workshop",
            description=(
                "A practical day of technology talks "
                "and hands-on sessions."
            ),
            location="Innovation Hall",
            event_date=date.today(),
            status="active",
            created_by=organizer.id
        )

        db.session.add(event)
        db.session.flush()

        start_time = datetime.now().replace(
            minute=0,
            second=0,
            microsecond=0
        )

        end_time = start_time.replace(
            hour=min(23, start_time.hour + 1)
        )

        session = WorkshopSession(
            event_id=event.id,
            title="Cybersecurity Essentials",
            starts_at=start_time,
            ends_at=end_time,
            capacity=40
        )

        db.session.add(session)
        db.session.commit()

        print(
            "Demo data created. Password for all demo accounts: Demo@12345"
        )

    # ---------------- DATABASE INITIALIZATION ----------------

    with app.app_context():
        db.create_all()

    return app


app = create_app()


if __name__ == "__main__":

    app.run(
        debug=os.environ.get("FLASK_DEBUG", "0") == "1"
    )
