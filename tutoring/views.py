from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from accounts.decorators import role_required
from accounts.models import Profile
from .forms import AvailabilitySlotForm, BookingForm, ReviewForm
from .models import AvailabilitySlot, Booking, Review
from .services import create_booking, transition_booking, tutor_rating


def tutor_list(request):
    tutors = Profile.objects.filter(role=Profile.Role.TUTOR, is_approved=True).select_related("user").annotate(
        rating=Avg("user__availability_slots__bookings__review__rating"),
        course_count=Count("user__courses", distinct=True),
    )
    return render(request, "tutoring/tutor_list.html", {"tutors": tutors})


def tutor_detail(request, tutor_id):
    tutor_profile = get_object_or_404(Profile.objects.select_related("user"), pk=tutor_id, role=Profile.Role.TUTOR, is_approved=True)
    slots = AvailabilitySlot.objects.filter(tutor=tutor_profile.user, date__gte=timezone.localdate()).order_by("date", "start_time")
    reviews = Review.objects.filter(booking__slot__tutor=tutor_profile.user).select_related("booking__student")
    return render(request, "tutoring/tutor_detail.html", {
        "tutor_profile": tutor_profile,
        "slots": slots,
        "reviews": reviews,
        "average_rating": tutor_rating(tutor_profile.user),
    })

@role_required(Profile.Role.TUTOR)
def tutor_dashboard(request):
    tutor = request.user
    course_count = tutor.courses.count()
    bookings = Booking.objects.filter(slot__tutor=tutor).select_related("student", "slot")
    return render(request, "tutoring/tutor_dashboard.html", {
        "course_count": course_count,
        "booking_count": bookings.count(),
        "pending_count": bookings.filter(status=Booking.Status.PENDING).count(),
        "average_rating": tutor_rating(tutor),
        "recent_bookings": bookings[:8],
    })

@role_required(Profile.Role.TUTOR)
def slot_list(request):
    slots = AvailabilitySlot.objects.filter(tutor=request.user).prefetch_related("bookings")
    return render(request, "tutoring/slot_list.html", {"slots": slots})

@role_required(Profile.Role.TUTOR)
def slot_create(request):
    form = AvailabilitySlotForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        slot = form.save(commit=False)
        slot.tutor = request.user
        try:
            slot.save()
            messages.success(request, "Availability slot published.")
            return redirect("tutoring:slot_list")
        except ValidationError as exc:
            form.add_error(None, exc)
    return render(request, "tutoring/slot_form.html", {"form": form, "title": "Publish availability"})

@role_required(Profile.Role.TUTOR)
def slot_delete(request, slot_id):
    slot = get_object_or_404(AvailabilitySlot, pk=slot_id, tutor=request.user)
    if request.method == "POST":
        if slot.bookings.exists():
            messages.error(request, "A slot with booking history cannot be deleted. This preserves the booking record.")
        else:
            slot.delete()
            messages.success(request, "Availability slot deleted.")
        return redirect("tutoring:slot_list")
    return render(request, "tutoring/slot_confirm_delete.html", {"slot": slot})

@role_required(Profile.Role.STUDENT)
def book_slot(request, slot_id):
    slot = get_object_or_404(AvailabilitySlot.objects.select_related("tutor", "tutor__profile"), pk=slot_id)
    if request.method != "POST":
        raise PermissionDenied("Bookings must be submitted using POST.")
    form = BookingForm(request.POST)
    if form.is_valid():
        try:
            booking = create_booking(student=request.user, slot_id=slot.pk, note=form.cleaned_data["note"])
            messages.success(request, "Your booking request was sent to the tutor.")
            return redirect("tutoring:my_bookings")
        except (ValidationError, PermissionError) as exc:
            messages.error(request, " ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc))
    else:
        messages.error(request, "Please check the booking details and try again.")
    return redirect("tutoring:tutor_detail", tutor_id=slot.tutor.profile.pk)

@role_required(Profile.Role.STUDENT)
def my_bookings(request):
    bookings = Booking.objects.filter(student=request.user).select_related("slot", "slot__tutor", "slot__tutor__profile").prefetch_related("review")
    return render(request, "tutoring/my_bookings.html", {"bookings": bookings})

@role_required(Profile.Role.TUTOR)
def tutor_bookings(request):
    bookings = Booking.objects.filter(slot__tutor=request.user).select_related("student", "slot")
    return render(request, "tutoring/tutor_bookings.html", {"bookings": bookings})

@role_required(Profile.Role.STUDENT, Profile.Role.TUTOR)
def update_booking_status(request, booking_id, action):
    if request.method != "POST":
        raise PermissionDenied("Booking changes require POST.")
    booking_queryset = Booking.objects.select_related("slot", "slot__tutor", "student")
    if request.user.profile.role == Profile.Role.STUDENT:
        booking = get_object_or_404(booking_queryset, pk=booking_id, student=request.user)
    else:
        booking = get_object_or_404(booking_queryset, pk=booking_id, slot__tutor=request.user)
    action_map = {
        "confirm": Booking.Status.CONFIRMED,
        "cancel": Booking.Status.CANCELLED,
        "done": Booking.Status.DONE,
    }
    new_status = action_map.get(action)
    if not new_status:
        raise PermissionDenied("Unknown booking action.")
    try:
        transition_booking(booking=booking, new_status=new_status, actor=request.user)
        messages.success(request, f"Booking status changed to {new_status}.")
    except (ValidationError, PermissionError) as exc:
        messages.error(request, " ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc))
    if request.user.profile.role == Profile.Role.TUTOR:
        return redirect("tutoring:tutor_bookings")
    return redirect("tutoring:my_bookings")

@role_required(Profile.Role.STUDENT)
def create_review(request, booking_id):
    booking = get_object_or_404(Booking.objects.select_related("slot", "slot__tutor"), pk=booking_id, student=request.user)
    if booking.status != Booking.Status.DONE:
        messages.error(request, "You can review the tutor only after the session is completed.")
        return redirect("tutoring:my_bookings")
    if hasattr(booking, "review"):
        messages.info(request, "You have already reviewed this session.")
        return redirect("tutoring:my_bookings")
    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        review = form.save(commit=False)
        review.booking = booking
        try:
            review.save()
            messages.success(request, "Thank you for your review!")
            return redirect("tutoring:my_bookings")
        except ValidationError as exc:
            form.add_error(None, exc)
    return render(request, "tutoring/review_form.html", {"form": form, "booking": booking})
