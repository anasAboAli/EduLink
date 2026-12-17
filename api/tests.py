from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from accounts.models import Profile
from courses.models import Category, Course, Lesson
from tutoring.models import AvailabilitySlot, Booking

class EduLinkAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student = User.objects.create_user(username="api_student", password="StrongPass123!")
        self.student.profile.role = Profile.Role.STUDENT
        self.student.profile.save()
        self.tutor = User.objects.create_user(username="api_tutor", password="StrongPass123!")
        self.tutor.profile.role = Profile.Role.TUTOR
        self.tutor.profile.is_approved = True
        self.tutor.profile.save()
        self.category = Category.objects.create(name="API Development")
        self.course = Course.objects.create(tutor=self.tutor, category=self.category, title="API Course", description="API description", is_published=True)
        Lesson.objects.create(course=self.course, title="API Lesson", content="Lesson content", order=1)

    def test_public_course_list_and_detail(self):
        response = self.client.get("/api/courses/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["title"], "API Course")
        detail = self.client.get(f"/api/courses/{self.course.pk}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["lessons"]), 1)

    def test_booking_api_requires_student_role(self):
        self.client.force_authenticate(user=self.tutor)
        response = self.client.get("/api/bookings/")
        self.assertEqual(response.status_code, 403)

    def test_student_can_create_and_list_booking(self):
        slot = AvailabilitySlot.objects.create(
            tutor=self.tutor,
            date=timezone.localdate() + timedelta(days=5),
            start_time="13:00",
            end_time="14:00",
        )
        self.client.force_authenticate(user=self.student)
        response = self.client.post("/api/bookings/", {"slot_id": slot.pk, "note": "API test"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], Booking.Status.PENDING)
        listing = self.client.get("/api/bookings/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data), 1)

    def test_booking_api_returns_404_for_missing_slot(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post("/api/bookings/", {"slot_id": 999999, "note": "Missing slot"}, format="json")
        self.assertEqual(response.status_code, 404)
