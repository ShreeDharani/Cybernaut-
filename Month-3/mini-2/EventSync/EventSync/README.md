# EventSync – Live Workshop Check-In

**Assigned title:** EventSync - Live Workshop Check-In  
**Framework:** Flask  
**Project type:** Real-time, role-based, database-backed workshop attendance application.

## 1. Features

- Participant self-registration with a unique participant code.
- Role-based access: Organizer, Checker, Participant.
- Organizer event creation/editing and session creation/pause/activation.
- Organizer participant directory with participant-code revocation/reactivation.
- Checker workflow to validate participant codes and check participants into sessions, including session time-window validation.
- Server-side duplicate prevention using a database unique constraint.
- Capacity protection using a single conditional database insert.
- Live attendance dashboard using five-second polling.
- Search and status filtering for events; event filtering for sessions.
- Audit history for accepted and rejected check-in attempts and key actions.
- CSRF protection, password hashing, secure session cookie settings and server-side authorization.
- Seed data and automated tests.

## 2. Requirements

- Python 3.10 or newer
- VS Code (recommended)
- A modern browser

## 3. Setup on Windows (VS Code)

1. Extract the ZIP file.
2. Open the `EventSync` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

5. Activate it:

   ```bash
   venv\\Scripts\\activate
   ```

6. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

7. Copy `.env.example` to `.env`. Change `SECRET_KEY` to a long random value before any public deployment. For local practice the app has a development fallback key.
8. Create demo data:

   ```bash
   flask --app app seed-demo
   ```

9. Start the website:

   ```bash
   flask --app app run --debug
   ```

10. Open `http://127.0.0.1:5000`.

## 4. Demo accounts

All demo accounts use password `Demo@12345`.

| Role | Email | Permission |
|---|---|---|
| Organizer | organizer@eventsync.demo | Events, sessions, audit, dashboard |
| Checker | checker@eventsync.demo | Session attendance check-in |
| Participant | participant@eventsync.demo | Profile and participant code |

Sample participant code: `EVT-DEMO2026`

The seed command skips if the database already contains users. To reset the local demo database, stop the server, delete `eventsync.db`, then run the seed command again.

## 5. User workflow

1. Organizer signs in and creates an event.
2. Organizer creates one or more sessions and sets capacity and timings.
3. Participant registers and receives a unique code (or uses the seeded demo participant).
4. Checker signs in, selects the active session and submits the participant code.
5. The server validates the session, its check-in time window, participant code status and available capacity.
6. The database records a successful check-in only once per participant per session.
7. The dashboard refreshes attendance information every five seconds.
8. Organizer reviews audit history.

## 6. Database design

- **User** – identity, email, password hash and role.
- **Event** – workshop title, description, location, date and status.
- **WorkshopSession** – event relationship, time window, capacity and active state.
- **Participant** – user relationship, unique participant code and active/revoked state.
- **Checkin** – session, participant, checker and timestamp. A unique constraint on `(session_id, participant_id)` guarantees no duplicate count.
- **AuditEntry** – actor, action, entity, result, detail, timestamp and IP address.

Relationship summary:
- One Event has many WorkshopSessions.
- One User may have one Participant profile.
- One WorkshopSession has many Checkins.
- One Participant may have many Checkins across different sessions.
- Each Checkin references one Participant, one Session and one Checker.

## 7. Real-time and concurrency design

The dashboard calls `/api/live-summary` every five seconds. The page displays the latest server timestamp and shows a connection warning if the request fails.

The check-in endpoint uses a conditional SQL `INSERT ... SELECT` that checks both the current count and whether the participant already exists in that session. The database unique constraint is the final protection against concurrent duplicate submissions. Sessions outside their configured start/end window and revoked participant codes are rejected. The server, not browser JavaScript, decides whether attendance is accepted.

## 8. Security and privacy

- Passwords are stored as Werkzeug password hashes, never plaintext.
- Role checks are performed on protected server routes.
- Flask-WTF CSRF protection is enabled for forms.
- Inputs are validated server-side and templates use Jinja autoescaping.
- Participant codes are random and unique.
- Use synthetic/demo information only. Do not enter Aadhaar, health, financial or personal address data.
- For production, configure a strong secret key, HTTPS, secure cookies, backups, rate limiting, and a production WSGI server. The development server is for local demonstration only.

## 9. Run automated tests

```bash
pytest -q
```

The included tests check one successful check-in, duplicate prevention, role denial and the live summary API.

## 10. Requirement mapping to the SRS

| SRS | Evidence in this project |
|---|---|
| FR-01 | Registration/login, role-protected routes, event/session create/read/update |
| FR-02 | SQLAlchemy persistent models, IDs, timestamps and constraints |
| FR-03 | Shared database records; role authorization |
| FR-04 | `/api/live-summary` and 5-second dashboard polling |
| FR-05 | Conditional insert and unique database constraint |
| FR-06 | Event and participant search, session filters, empty/error/forbidden states |
| FR-07 | AuditEntry table and organizer audit page |
| FR-08 | `seed-demo` CLI command, README and pytest suite |

## 11. Suggested two-browser demo

- Browser 1: sign in as Organizer and keep the dashboard open.
- Browser 2: sign in as Checker and open Live check-in.
- Submit `EVT-DEMO2026` to the demo session.
- Observe Browser 1 update within five seconds.
- Submit the same code again. The second attempt must be rejected and the total must remain unchanged.
- Submit a made-up code and show the rejected state.
- Sign in as Organizer and open Audit history to show accepted and rejected actions.

## 12. Report and viva topics

Explain Flask routing, SQLAlchemy ORM, primary/foreign keys, unique constraints, role-based access control, CSRF, password hashing, conditional SQL insert, polling, audit logging and test cases. Include your own screenshots, Git commits, mentor change challenge and test results in the final report.

**Important:** This is a complete educational starter implementation aligned to the supplied SRS. Run it locally, execute the tests, inspect each workflow and be ready to explain and modify the code. Do not claim mentor approval or a completed live two-browser test until you have actually demonstrated it.


## Visual design update

The interface uses a distinctive "Field Notes" visual direction: warm paper backgrounds,
deep forest-ink navigation, electric citron primary actions, coral destructive actions,
and lilac secondary actions. Buttons have purpose-specific silhouettes, hover/active
feedback, visible keyboard focus, and reduced-motion support. The live check-in action
uses its own dark-and-citron treatment to distinguish it from ordinary navigation and
form actions.
