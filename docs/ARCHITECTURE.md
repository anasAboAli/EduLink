# EduLink architecture

## Project layout

```text
EduLink/
├── config/                  # Settings, root URLs, WSGI and ASGI
├── accounts/                # Profile, authentication, role policy, middleware
├── courses/                 # Category, Course, Lesson, Enrollment, Session favorites
├── tutoring/                # AvailabilitySlot, Booking, Review, booking services
├── api/                     # DRF serializers, permissions, API views and URLs
├── templates/               # Shared base template and app templates
├── static/css/              # Shared responsive stylesheet
├── docs/                    # ERD and deployment/architecture documentation
├── tests.py                 # Core business-rule and access tests
├── requirements.txt
└── manage.py
```

## Request flow

1. Django's authentication middleware identifies the user.
2. `UserActivityMiddleware` updates the profile's last activity at most every five minutes.
3. Function-based views handle page requests. `role_required()` enforces role boundaries on protected views.
4. Forms validate submitted data and models enforce relational constraints and data validation.
5. Booking creation and booking status transitions pass through `tutoring.services`, where ownership, tutor approval, time windows, and valid state changes are checked.
6. The API uses DRF serializers and role permissions, then calls the same booking service as the HTML interface.
7. Templates inherit from `base.html`, so the navigation, messages, and footer remain consistent.

## Data ownership boundaries

- A tutor's course and lesson management querysets are always filtered by `tutor=request.user`.
- A student sees bookings filtered by `student=request.user`.
- Public course and tutor queries include only approved tutors.
- Students cannot use tutor management views; tutors cannot use student enrollment/booking views.
- Reviews are connected one-to-one to a booking and can be created only by the booking's student after the booking becomes `done`.

## Database and deployment choice

MySQL is the default local database. `DB_ENGINE=sqlite` switches the configuration to SQLite for automated checks or the permitted PythonAnywhere deployment target. The apps and models do not change between the two database engines.
