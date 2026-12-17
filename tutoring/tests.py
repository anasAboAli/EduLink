from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from accounts.models import Profile
from courses.models import Category, Course, Lesson, Enrollment
from tutoring.models import AvailabilitySlot, Booking, Review
from tutoring.services import create_booking, transition_booking

class EduLinkBusinessRulesTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username="student1", password="StrongPass123!")
        self.student.profile.role = Profile.Role.STUDENT
        self.student.profile.save()
        self.tutor = User.objects.create_user(username="tutor1", password="StrongPass123!")
        self.tutor.profile.role = Profile.Role.TUTOR
        self.tutor.profile.is_approved = True
        self.tutor.profile.save()
        self.category = Category.objects.create(name="Programming")
        self.course = Course.objects.create(tutor=self.tutor, category=self.category, title="Django Basics", description="A test course", is_published=True)
        self.lesson_one = Lesson.objects.create(course=self.course, title="Lesson 1", content="Content", order=1)
        self.lesson_two = Lesson.objects.create(course=self.course, title="Lesson 2", content="Content", order=2)
        self.future_date = timezone.localdate() + timedelta(days=3)

    def make_slot(self, start="14:00", end="15:00"):
        return AvailabilitySlot.objects.create(tutor=self.tutor, date=self.future_date, start_time=start, end_time=end)

    def test_enrollment_is_unique_and_progress_is_calculated(self):
        enrollment = Enrollment.objects.create(student=self.student, course=self.course)
        enrollment.mark_lesson_completed(self.lesson_one)
        self.assertEqual(enrollment.progress_percentage, 50)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(student=self.student, course=self.course)

    def test_lesson_from_another_course_cannot_be_completed(self):
        other_course = Course.objects.create(tutor=self.tutor, category=self.category, title="Other Course", description="Other")
        other_lesson = Lesson.objects.create(course=other_course, title="Other lesson", content="", order=1)
        enrollment = Enrollment.objects.create(student=self.student, course=self.course)
        with self.assertRaises(ValidationError):
            enrollment.mark_lesson_completed(other_lesson)

    def test_slot_overlap_is_rejected(self):
        self.make_slot("14:00", "15:00")
        overlapping = AvailabilitySlot(tutor=self.tutor, date=self.future_date, start_time="14:30", end_time="15:30")
        with self.assertRaises(ValidationError):
            overlapping.full_clean()

    def test_slot_end_must_follow_start(self):
        invalid = AvailabilitySlot(tutor=self.tutor, date=self.future_date, start_time="15:00", end_time="14:00")
        with self.assertRaises(ValidationError):
            invalid.full_clean()

    def test_slot_can_only_have_one_active_booking_and_cancel_releases_it(self):
        slot = self.make_slot()
        booking = create_booking(student=self.student, slot_id=slot.pk)
        with self.assertRaises(ValidationError):
            create_booking(student=self.student, slot_id=slot.pk)
        transition_booking(booking=booking, new_status=Booking.Status.CANCELLED, actor=self.student)
        another_student = User.objects.create_user(username="student2", password="StrongPass123!")
        another_student.profile.role = Profile.Role.STUDENT
        another_student.profile.save()
        new_booking = create_booking(student=another_student, slot_id=slot.pk)
        self.assertEqual(new_booking.status, Booking.Status.PENDING)

    def test_booking_lifecycle_and_review_rule(self):
        slot = self.make_slot()
        booking = create_booking(student=self.student, slot_id=slot.pk)
        with self.assertRaises(ValidationError):
            Review(booking=booking, rating=5, comment="Early review").full_clean()
        transition_booking(booking=booking, new_status=Booking.Status.CONFIRMED, actor=self.tutor)
        with self.assertRaises(ValidationError):
            transition_booking(booking=booking, new_status=Booking.Status.DONE, actor=self.tutor)
        with patch(
            "tutoring.services.timezone.now",
            return_value=slot.ends_at + timedelta(minutes=1)):
                booking = transition_booking(
                    booking=booking,
                    new_status=Booking.Status.DONE,
                    actor=self.tutor
                )
                review = Review.objects.create(
                booking=booking,
                rating=5,
                comment="Excellent"
                )
        self.assertEqual(review.rating, 5)
        with self.assertRaises(ValidationError):
            Review.objects.create(booking=booking, rating=4, comment="Second review")

    def test_only_related_tutor_can_confirm_booking(self):
        slot = self.make_slot()
        booking = create_booking(student=self.student, slot_id=slot.pk)
        other_tutor = User.objects.create_user(username="tutor2", password="StrongPass123!")
        other_tutor.profile.role = Profile.Role.TUTOR
        other_tutor.profile.is_approved = True
        other_tutor.profile.save()
        with self.assertRaises(ValidationError):
            transition_booking(booking=booking, new_status=Booking.Status.CONFIRMED, actor=other_tutor)

class EduLinkAccessTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(username="webstudent", password="StrongPass123!")
        self.student.profile.role = Profile.Role.STUDENT
        self.student.profile.save()
        self.tutor = User.objects.create_user(username="webtutor", password="StrongPass123!")
        self.tutor.profile.role = Profile.Role.TUTOR
        self.tutor.profile.is_approved = True
        self.tutor.profile.save()
        self.category = Category.objects.create(name="Design")
        self.course = Course.objects.create(tutor=self.tutor, category=self.category, title="UI Design", description="A published course", is_published=True)

    def test_public_course_list_displays_published_courses(self):
        response = self.client.get("/courses/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "UI Design")

    def test_unapproved_tutor_course_is_not_public(self):
        self.tutor.profile.is_approved = False
        self.tutor.profile.save()
        response = self.client.get("/courses/")
        self.assertNotContains(response, "UI Design")

    def test_course_enrollment_requires_student(self):
        self.client.force_login(self.tutor)
        response = self.client.post(f"/courses/{self.course.pk}/enroll/")
        self.assertEqual(response.status_code, 403)
