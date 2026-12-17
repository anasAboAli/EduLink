# EduLink — Project Documentation

> Complete the identity and hosting fields before submission. Do not publish this file while placeholders remain.

## Student information

- **Student name:** [Enter your full name]
- **University ID:** [Enter your university ID]
- **Course:** Advanced Web Programming — Django
- **Project:** EduLink — An Integrated Educational Platform
- **Academic year:** 2026–2027

## Project links

- **Public website:** [Add the PythonAnywhere URL after deployment]
- **GitHub repository:** [Add the GitHub repository URL]
- **API base URL:** [Add the deployed URL followed by `/api/`]

## Project description

EduLink is an integrated educational web platform that combines self-paced recorded courses with private tutoring sessions. It provides three roles: student, tutor, and administrator. Students can browse approved courses, enroll, study lessons, track progress, find approved tutors, book available sessions, and review tutors after completed sessions. Tutors can manage their courses and lessons, publish availability, process booking requests, and review their teaching statistics. Administrators approve tutors and oversee the platform's categories, courses, bookings, and reviews.

## Technologies

- Python 3.11+
- Django 5.2
- MySQL for local development
- SQLite for the permitted PythonAnywhere deployment configuration
- Django REST Framework
- Bootstrap 5, HTML, CSS
- Git and GitHub

## Application architecture

The project is separated into the following apps:

1. `accounts`: user profiles, roles, authentication, role decorator, activity middleware, tutor approval action.
2. `courses`: categories, courses, lessons, enrollments, progress calculation, and session favorites.
3. `tutoring`: availability slots, bookings, booking state transitions, and reviews.
4. `api`: REST serializers, permissions, and endpoints.

The database ERD is included in `docs/erd.png`, `docs/erd.svg`, and `docs/erd.mmd`.

## How to run

Follow the complete setup guide in `README.md`. In summary:

```bash
pip install -r requirements.txt
# Configure .env with MySQL credentials for local development.
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Optional demonstration data:

```bash
python manage.py seed_demo
```

## Demonstration accounts

The `seed_demo` command creates these local-review accounts (same password for all):

- Administrator: `demo_admin`
- Approved tutor: `demo_tutor`
- Student: `demo_student`
- Password: `DemoEduLink2027!`

Change or remove these accounts before public deployment.

## API examples

- `GET /api/courses/` — list published courses.
- `GET /api/courses/1/` — retrieve course details and lessons.
- `GET /api/bookings/` — retrieve the authenticated student's bookings.
- `POST /api/bookings/` — create a booking, using JSON such as `{"slot_id": 1, "note": "Help me with Django models."}`.

## Business rules

BR-1 through BR-10 are described with their implementation locations in `README.md`. Booking status transitions are validated in `tutoring/services.py`; the same service is used by HTML views and the REST API.

## Final verification

- [ ] `python manage.py check` passes.
- [ ] `python manage.py test` passes.
- [ ] Registration and login/logout tested.
- [ ] Tutor approval tested from Django Admin.
- [ ] Student enrollment and progress tested.
- [ ] Tutor availability and overlap validation tested.
- [ ] Booking lifecycle and review restrictions tested.
- [ ] API permissions and endpoints tested.
- [ ] GitHub repository is public or shared with the instructor.
- [ ] PythonAnywhere deployment works and demo accounts are available.
