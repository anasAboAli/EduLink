from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Avg
from django.utils import timezone
from accounts.models import Profile
from .models import AvailabilitySlot, Booking, Review

@transaction.atomic
def create_booking(*, student, slot_id, note=""):
    if not student.is_authenticated or not hasattr(student, "profile") or student.profile.role != Profile.Role.STUDENT:
        raise PermissionError("Only student accounts can book a session.")
    slot = AvailabilitySlot.objects.select_for_update().select_related("tutor", "tutor__profile").get(pk=slot_id)
    if not slot.tutor.profile.is_approved:
        raise ValidationError("This tutor is not approved for bookings.")
    if slot.tutor_id == student.pk:
        raise ValidationError("You cannot book your own session.")
    if slot.starts_at <= timezone.now():
        raise ValidationError("A session that has already started or ended cannot be booked.")
    if Booking.objects.filter(slot=slot, status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]).exists():
        raise ValidationError("This time slot has already been booked.")
    try:
        booking = Booking(student=student, slot=slot, note=note, status=Booking.Status.PENDING)
        booking.full_clean()
        booking.save()
        return booking
    except IntegrityError as exc:
        raise ValidationError("This time slot has already been booked.") from exc

@transaction.atomic
def transition_booking(*, booking, new_status, actor):
    """Enforce the exact booking lifecycle and ownership rules from the brief."""
    booking = Booking.objects.select_for_update().select_related("student", "slot", "slot__tutor").get(pk=booking.pk)
    current = booking.status
    tutor = booking.slot.tutor
    is_student = actor.pk == booking.student_id and getattr(getattr(actor, "profile", None), "role", None) == Profile.Role.STUDENT
    is_tutor = actor.pk == tutor.pk and getattr(getattr(actor, "profile", None), "role", None) == Profile.Role.TUTOR
    now = timezone.now()

    if current == Booking.Status.PENDING and new_status == Booking.Status.CONFIRMED and is_tutor:
        pass
    elif current == Booking.Status.PENDING and new_status == Booking.Status.CANCELLED and (is_student or is_tutor):
        pass
    elif current == Booking.Status.CONFIRMED and new_status == Booking.Status.DONE and is_tutor:
        if now < booking.slot.ends_at:
            raise ValidationError("The session can be marked as done only after its end time.")
    elif current == Booking.Status.CONFIRMED and new_status == Booking.Status.CANCELLED and (is_student or is_tutor):
        if now >= booking.slot.starts_at:
            raise ValidationError("A confirmed session can be cancelled only before it starts.")
    else:
        raise ValidationError(f"Invalid booking transition: {current} → {new_status}.")

    booking.status = new_status
    booking.save(update_fields=["status", "updated_at"])
    return booking


def tutor_rating(tutor):
    result = Review.objects.filter(booking__slot__tutor=tutor).aggregate(value=Avg("rating"))["value"]
    return round(result, 1) if result is not None else 0
