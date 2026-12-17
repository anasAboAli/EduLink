from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError, NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.models import Profile
from courses.models import Course
from tutoring.models import Booking, AvailabilitySlot
from .permissions import IsStudent
from .serializers import CourseListSerializer, CourseDetailSerializer, BookingReadSerializer, BookingCreateSerializer


def public_courses():
    return Course.objects.filter(is_published=True, tutor__profile__role=Profile.Role.TUTOR, tutor__profile__is_approved=True).select_related("tutor", "category").prefetch_related("lessons")

class CourseListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CourseListSerializer
    queryset = public_courses()

class CourseDetailAPIView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = CourseDetailSerializer
    queryset = public_courses()

class BookingListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        bookings = Booking.objects.filter(student=request.user).select_related("slot", "slot__tutor")
        return Response(BookingReadSerializer(bookings, many=True).data)

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        try:
            booking = serializer.save()
        except AvailabilitySlot.DoesNotExist as exc:
            raise NotFound("Availability slot not found.") from exc
        except (DjangoValidationError, PermissionError) as exc:
            detail = getattr(exc, "messages", None) or str(exc)
            raise ValidationError({"detail": detail}) from exc
        return Response(BookingReadSerializer(booking).data, status=status.HTTP_201_CREATED)
