from datetime import timedelta
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import Profile
from courses.models import Category, Course, Lesson
from tutoring.models import AvailabilitySlot

class Command(BaseCommand):
    help = "Create local demonstration users and sample EduLink content."

    def handle(self, *args, **options):
        demo_password = "DemoEduLink2027!"
        admin, _ = User.objects.get_or_create(username="demo_admin", defaults={"email": "admin@example.com", "first_name": "Demo", "last_name": "Admin", "is_staff": True, "is_superuser": True})
        admin.is_staff = True
        admin.is_superuser = True
        admin.set_password(demo_password)
        admin.save()
        admin.profile.role = Profile.Role.ADMIN
        admin.profile.is_approved = True
        admin.profile.save()

        tutor, _ = User.objects.get_or_create(username="demo_tutor", defaults={"email": "tutor@example.com", "first_name": "Sarah", "last_name": "Tutor"})
        tutor.set_password(demo_password)
        tutor.save()
        tutor.profile.role = Profile.Role.TUTOR
        tutor.profile.is_approved = True
        tutor.profile.specialization = "Web Development"
        tutor.profile.hourly_rate = Decimal("15.00")
        tutor.profile.bio = "A sample tutor profile for exploring the platform."
        tutor.profile.save()

        student, _ = User.objects.get_or_create(username="demo_student", defaults={"email": "student@example.com", "first_name": "Omar", "last_name": "Student"})
        student.set_password(demo_password)
        student.save()
        student.profile.role = Profile.Role.STUDENT
        student.profile.is_approved = True
        student.profile.save()

        category, _ = Category.objects.get_or_create(name="Web Development", defaults={"description": "Build modern websites and applications."})
        course, _ = Course.objects.get_or_create(
            title="Python and Django Foundations",
            defaults={"tutor": tutor, "category": category, "description": "Learn Python fundamentals, Django models, views, templates, and deployment through a practical introduction.", "level": Course.Level.BEGINNER, "price": Decimal("0.00"), "is_published": True},
        )
        course.tutor = tutor
        course.category = category
        course.is_published = True
        course.save()
        Lesson.objects.get_or_create(course=course, order=1, defaults={"title": "Introduction to Python", "content": "Python is a readable, general-purpose programming language. In this lesson, explore variables, data types, conditions, and loops."})
        Lesson.objects.get_or_create(course=course, order=2, defaults={"title": "Understanding Django", "content": "Django is a Python web framework. Learn how projects, apps, URL patterns, views, and templates work together."})

        target_date = timezone.localdate() + timedelta(days=7)
        AvailabilitySlot.objects.get_or_create(tutor=tutor, date=target_date, start_time="15:00", end_time="16:00")
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write("Demo users: demo_admin, demo_tutor, demo_student")
        self.stdout.write(f"Shared demo password: {demo_password}")
