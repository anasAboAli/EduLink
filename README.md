# EduLink — An Integrated Educational Platform

EduLink combines self-paced recorded courses with private tutoring sessions. It is built with Django, MySQL, Django REST Framework, inherited Django templates, and Bootstrap.

## 1. Technology and architecture

- **Backend:** Python 3.11+ and Django 5.2.
- **Database:** MySQL for local development. SQLite is configured for PythonAnywhere deployment, as specified in the project brief.
- **REST API:** Django REST Framework.
- **UI:** Django Function-Based Views, inherited templates, Bootstrap 5, and organized static files.
- **Version control:** Git and GitHub.

The project is intentionally divided into four Django apps. Keep new features inside the app that owns the relevant domain:

| App | Responsibility |
|---|---|
| `accounts` | User profiles, student/tutor roles, registration, login, role decorator, activity middleware, tutor approval action |
| `courses` | Categories, courses, lessons, enrollments, lesson completion, progress, favorites stored in Session |
| `tutoring` | Tutor availability, booking lifecycle, reviews, tutor dashboard and booking workflows |
| `api` | REST serializers, permissions, and the required endpoints |

`config` contains project settings, root URL configuration, and ASGI/WSGI entry points. Shared HTML templates are under `templates/`, and shared CSS is under `static/`.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/erd.svg`](docs/erd.svg) for the architecture and database diagram.

## 2. Features implemented

### Visitor
- Browse published courses from approved tutors.
- Search courses by title or description, filter by category and level, and paginate results.
- Browse approved tutor profiles, ratings, and published availability.
- Save favorite courses in the current browser session.

### Student
- Register, log in, log out, and update a profile.
- Enroll in a course once only.
- Open course lessons, mark lessons as completed, and see a calculated progress percentage.
- Request tutoring sessions from future, available tutor slots.
- View and cancel personal bookings.
- Submit one review for a completed booking.

### Tutor
- Register with a tutor role. New tutor accounts remain unapproved until an administrator approves them.
- Create, edit, and delete owned courses and lessons.
- Publish future availability slots without overlapping slots.
- Accept or reject pending booking requests.
- Mark a confirmed session as done only after its end time.
- View a dashboard with course count, booking count, pending requests, and average rating.

### Administrator
- Use Django Admin to manage categories, courses, lessons, bookings, and reviews.
- Approve tutors through the **Approve selected tutor accounts** admin action on Profiles.

### REST API

| Method | Endpoint | Description | Access |
|---|---|---|---|
| `GET` | `/api/courses/` | List published courses from approved tutors | Public |
| `GET` | `/api/courses/{id}/` | Course details and lessons | Public |
| `GET` | `/api/bookings/` | Current student's bookings | Student |
| `POST` | `/api/bookings/` | Create a booking for a slot | Student |

Example booking request:

```json
{
  "slot_id": 1,
  "note": "Please help me understand Django models."
}
```

The API uses session/basic authentication supported by DRF. Booking validation errors are returned as HTTP 400, permission failures as HTTP 403, and missing records as HTTP 404.

## 3. Business rules

All rules are checked by server-side code and are not dependent on hiding interface controls.

| Rule | Enforcement location |
|---|---|
| BR-1: Unapproved tutors are hidden and cannot receive bookings | Course/tutor public querysets; booking service |
| BR-2: One enrollment per student and course | Database unique constraint |
| BR-3: Progress = completed lessons ÷ total lessons × 100 | `Enrollment.progress_percentage` |
| BR-4: Availability must be future-dated and end after start | `AvailabilitySlot.clean()` |
| BR-5: A tutor cannot publish overlapping availability | `AvailabilitySlot.clean()` |
| BR-6: Only one active booking per slot; cancellation releases the slot | `create_booking()` and conditional unique constraint |
| BR-7: Only the listed booking status transitions are accepted | `transition_booking()` |
| BR-8: A review requires a done booking and is unique per booking | `Review.clean()` and one-to-one relation |
| BR-9: Student/tutor permissions are role-restricted | `role_required`, model checks, API permissions |
| BR-10: Users access only their own data | Querysets scoped to the signed-in user |

Allowed booking transitions:

- `pending → confirmed`: tutor only.
- `pending → cancelled`: student or tutor.
- `confirmed → done`: tutor only, after the session end time.
- `confirmed → cancelled`: student or tutor, before the session start time.

Any other transition is rejected.

## 4. Local setup (MySQL)

### Requirements
- Python 3.11 or later.
- MySQL Server 8 or compatible.
- Git (optional but recommended).

### Steps

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   # macOS/Linux
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create the database in MySQL:

   ```sql
   CREATE DATABASE edulink_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

4. Copy `.env.example` to `.env` and set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`. Keep `DB_ENGINE=mysql` for local development.

5. Apply migrations and create an administrator:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. Optionally create demonstration users and starter content:

   ```bash
   python manage.py seed_demo
   ```

7. Start the development server:

   ```bash
   python manage.py runserver
   ```

8. Open `http://127.0.0.1:8000/`. The admin panel is at `http://127.0.0.1:8000/admin/`.

### Demo accounts
Created by `python manage.py seed_demo`:

| Role | Username | Password |
|---|---|---|
| Administrator | `demo_admin` | `DemoEduLink2027!` |
| Approved tutor | `demo_tutor` | `DemoEduLink2027!` |
| Student | `demo_student` | `DemoEduLink2027!` |

These are demonstration credentials for local review only. Change or remove them before making a public deployment.

## 5. Automated checks

Run the Django system check and test suite:

```bash
python manage.py check
python manage.py test
```

If MySQL is not available on the machine running the tests, use SQLite for that test process only:

```bash
# Windows PowerShell
$env:DB_ENGINE="sqlite"
python manage.py test

# macOS/Linux
DB_ENGINE=sqlite python manage.py test
```

The regular local configuration remains MySQL by default.

## 6. PythonAnywhere deployment

The project brief explicitly allows SQLite for PythonAnywhere. On the PythonAnywhere Bash console:

```bash
pip install -r requirements.txt
```

Set environment variables for the hosted application:

```text
DB_ENGINE=sqlite
DEBUG=False
SECRET_KEY=<a long random production secret>
ALLOWED_HOSTS=<your-username>.pythonanywhere.com
```

Then run:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_demo
```

In the PythonAnywhere **Web** tab, create a Django WSGI application and point it at this project's `config.wsgi.application`. A minimal WSGI file is shown in [`docs/PYTHONANYWHERE.md`](docs/PYTHONANYWHERE.md). Set the source-code path and virtualenv path to the deployed project locations, then reload the web app.

Before public launch, replace demo passwords, set a real secret key, confirm `DEBUG=False`, configure `ALLOWED_HOSTS`, and test the deployed pages and API.

## 7. GitHub submission

```bash
git init
git add .
git commit -m "Build EduLink educational platform"
git branch -M main
git remote add origin <your-github-repository-url>
git push -u origin main
```

The `.gitignore` excludes `.env`, local databases, and generated static files. Do not commit secrets or real user data.

## 8. Submission checklist

- [x] Django source code and `requirements.txt`.
- [x] Four separated Django apps: accounts, courses, tutoring, and api.
- [x] Eight application models and required relationship types.
- [x] Inherited templates, built-in filters, custom `rating_stars` filter, static CSS, responsive Bootstrap UI.
- [x] Function-based page views and named URLs.
- [x] Forms, validation, CSRF, and success/error messages.
- [x] Customized Django Admin and tutor approval action.
- [x] Registration, login/logout, custom role decorator, and user activity middleware.
- [x] Session-based favorites.
- [x] BR-1 through BR-10 implemented server-side.
- [x] Course search, category/level filtering, and pagination.
- [x] Three required REST resource endpoints with serializers and permissions.
- [x] ERD, architecture notes, documentation template, and deployment instructions.
- [ ] Publish to GitHub and insert the final repository URL in `DOCUMENTATION.md`.
- [ ] Deploy to PythonAnywhere and insert the public URL in `DOCUMENTATION.md`.
- [ ] Run final tests against the target Python/MySQL environment and complete a browser acceptance test.

## Optional bonus features

The brief classifies chat, token authentication, dashboard charts, and in-site notifications as optional. They are intentionally outside this required-feature baseline; the required session-authenticated API, tutor dashboard statistics, and complete booking workflow are included.
