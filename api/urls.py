from django.urls import path
from .views import CourseListAPIView, CourseDetailAPIView, BookingListCreateAPIView

urlpatterns = [
    path("courses/", CourseListAPIView.as_view(), name="api-course-list"),
    path("courses/<int:pk>/", CourseDetailAPIView.as_view(), name="api-course-detail"),
    path("bookings/", BookingListCreateAPIView.as_view(), name="api-bookings"),
]
