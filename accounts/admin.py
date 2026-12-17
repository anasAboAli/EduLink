from django.contrib import admin, messages
from .models import Profile

@admin.action(description="Approve selected tutor accounts")
def approve_tutors(modeladmin, request, queryset):
    updated = queryset.filter(role=Profile.Role.TUTOR, is_approved=False).update(is_approved=True)
    modeladmin.message_user(request, f"Approved {updated} tutor account(s).", messages.SUCCESS)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "is_approved", "specialization", "hourly_rate", "last_activity")
    list_filter = ("role", "is_approved")
    search_fields = ("user__username", "user__first_name", "user__last_name", "user__email", "specialization")
    actions = (approve_tutors,)
