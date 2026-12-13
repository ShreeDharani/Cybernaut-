# VolunteerConnect – Live Shift Planner

A Django application for volunteer coordination, event scheduling, shift signup, attendance, announcements and audit history.

## Included
- Role-based user profiles: volunteer, organizer, zone lead and admin
- Event and shift management
- Capacity validation, duplicate signup prevention and overlapping-shift checks
- Attendance management and CSV export
- Announcements and audit logs
- Dashboard with periodic live summary refresh
- Responsive Bootstrap-based UI
- SQLite for local development; PostgreSQL via `DATABASE_URL` in production
- Render deployment blueprint

## 1. Run locally (Windows)

Install Python 3.11 or 3.12. Open this folder in VS Code, then in its terminal:

```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations planner
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/

For macOS/Linux, activate with `source .venv/bin/activate`.

## 2. Create your first admin and organizer

Create a superuser using `createsuperuser`. Sign in at `/admin/`.
In Django admin, create Zones and Events. Register a normal user through the website.
To promote a user, open Profiles in Django admin and change their role to Organizer or Zone Lead.

## 3. Deploy to Render

1. Push this project folder to a GitHub repository.
2. Sign in to Render and choose **New → Blueprint**.
3. Connect the repository containing `render.yaml`.
4. Review and deploy the web service and PostgreSQL database.
5. Wait for the build and migration to finish.
6. Open the deployed `/admin/` route and create a superuser. If needed, use Render Shell:
   `python manage.py createsuperuser`
7. Register volunteers from the public registration page.

If you deploy manually instead of using the Blueprint:
- Build command: `./build.sh`
- Start command: `gunicorn config.wsgi:application`
- Set `SECRET_KEY` to a strong random value
- Set `DEBUG=False`
- Set `DATABASE_URL` to your managed PostgreSQL connection string
- Set `ALLOWED_HOSTS` to your deployed hostname

## 4. Important setup notes
- The `render.yaml` Blueprint provisions a Render PostgreSQL database. Free-tier availability and retention policies depend on Render's current plans.
- Do not commit `.env`, database files, credentials or production secrets.
- For production, set `CSRF_TRUSTED_ORIGINS` if using a custom domain.
- Set roles through Django admin; public self-registration always creates a Volunteer profile.
- This starter records important application actions. Add audit events to any new workflow you implement.
- Dashboard counters refresh every 20 seconds using a JSON endpoint. The page does not use WebSockets.
- Before a formal assessment, test concurrency against PostgreSQL with multiple browser sessions. SQLite is intended for local development.
- Add automated tests and review the project against your mentor's acceptance checklist before final submission.

## 5. Suggested demo flow
1. Admin creates a zone, event and shifts.
2. Volunteer A registers and signs up for a shift.
3. Volunteer A attempts to sign up for an overlapping shift; the app rejects it.
4. A second volunteer fills the last slot; another signup is rejected when full.
5. Organizer records attendance.
6. Organizer publishes an announcement and downloads attendance CSV.
7. Show activity history and dashboard refresh in another browser.

## Project structure
```text
VolunteerConnect/
├── config/
├── planner/
│   ├── migrations/
│   ├── admin.py
│   ├── decorators.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── static/css/app.css
├── templates/
├── build.sh
├── manage.py
├── render.yaml
└── requirements.txt
```
