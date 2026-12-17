from django.contrib import admin
from .models import AvailabilitySlot, Booking, Review

@admin.register(AvailabilitySlot)
class AvailabilitySlotAdmin(admin.ModelAdmin):
    list_display = ("tutor", "date", "start_time", "end_time")
    list_filter = ("date",)
    search_fields = ("tutor__username",)

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("student", "slot", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("student__username", "slot__tutor__username")
    readonly_fields = ("student", "slot", "status", "note", "created_at", "updated_at")

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("booking", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("booking__student__username", "booking__slot__tutor__username", "comment")
