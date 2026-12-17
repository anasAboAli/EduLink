from datetime import datetime
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

class AvailabilitySlot(models.Model):
    tutor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="availability_slots")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("date", "start_time")
        indexes = [models.Index(fields=("tutor", "date", "start_time"))]

    def clean(self):
        errors = {}
        if self.end_time and self.start_time and self.end_time <= self.start_time:
            errors["end_time"] = "The end time must be after the start time."
        if self.date and self.start_time:
            start_dt = timezone.make_aware(datetime.combine(self.date, self.start_time), timezone.get_current_timezone())
            if start_dt <= timezone.now():
                errors["date"] = "An availability slot must start in the future."
        if self.tutor_id and hasattr(self.tutor, "profile") and self.tutor.profile.role != "tutor":
            errors["tutor"] = "Only tutor accounts can publish availability."
        if self.date and self.start_time and self.end_time:
            overlaps = AvailabilitySlot.objects.filter(
                tutor_id=self.tutor_id,
                date=self.date,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            ).exclude(pk=self.pk)
            if overlaps.exists():
                errors["start_time"] = "This slot overlaps another availability slot."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def starts_at(self):
        return timezone.make_aware(datetime.combine(self.date, self.start_time), timezone.get_current_timezone())

    @property
    def ends_at(self):
        return timezone.make_aware(datetime.combine(self.date, self.end_time), timezone.get_current_timezone())

    @property
    def is_bookable(self):
        return self.starts_at > timezone.now() and not self.bookings.filter(status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]).exists()

    def __str__(self):
        return f"{self.tutor.username}: {self.date} {self.start_time}-{self.end_time}"

class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        DONE = "done", "Done"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_bookings")
    slot = models.ForeignKey(AvailabilitySlot, on_delete=models.PROTECT, related_name="bookings")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("slot",),
                condition=Q(status__in=["pending", "confirmed"]),
                name="unique_active_booking_per_slot",
            )
        ]
        indexes = [models.Index(fields=("status", "created_at"))]

    def clean(self):
        if self.student_id and hasattr(self.student, "profile") and self.student.profile.role != "student":
            raise ValidationError({"student": "Only students can create bookings."})
        if self.slot_id:
            if self.student_id == self.slot.tutor_id:
                raise ValidationError({"student": "A tutor cannot book their own session."})
            if self.status == self.Status.PENDING and self.slot.starts_at <= timezone.now():
                raise ValidationError({"slot": "A session that has already started cannot be booked."})
            if not self.slot.tutor.profile.is_approved:
                raise ValidationError({"slot": "This tutor is not approved for bookings."})

    @property
    def tutor(self):
        return self.slot.tutor

    def __str__(self):
        return f"{self.student.username} → {self.tutor.username} ({self.status})"

class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="review")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def clean(self):
        if self.booking_id and self.booking.status != Booking.Status.DONE:
            raise ValidationError({"booking": "A review is allowed only after the session is marked done."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.rating}/5 for {self.booking}"
