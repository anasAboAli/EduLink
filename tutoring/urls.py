from django.urls import path
from . import views

app_name = "tutoring"
urlpatterns = [
    path("tutors/", views.tutor_list, name="tutor_list"),
    path("tutors/<int:tutor_id>/", views.tutor_detail, name="tutor_detail"),
    path("dashboard/", views.tutor_dashboard, name="tutor_dashboard"),
    path("availability/", views.slot_list, name="slot_list"),
    path("availability/add/", views.slot_create, name="slot_create"),
    path("availability/<int:slot_id>/delete/", views.slot_delete, name="slot_delete"),
    path("slots/<int:slot_id>/book/", views.book_slot, name="book_slot"),
    path("bookings/", views.my_bookings, name="my_bookings"),
    path("bookings/manage/", views.tutor_bookings, name="tutor_bookings"),
    path("bookings/<int:booking_id>/<str:action>/", views.update_booking_status, name="update_booking_status"),
    path("bookings/<int:booking_id>/review/", views.create_review, name="create_review"),
]
