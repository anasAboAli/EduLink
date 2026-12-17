from rest_framework.permissions import BasePermission, SAFE_METHODS
from accounts.models import Profile

class IsStudent(BasePermission):
    message = "Only student accounts may access this endpoint."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and hasattr(request.user, "profile") and request.user.profile.role == Profile.Role.STUDENT)

class IsTutor(BasePermission):
    message = "Only tutor accounts may access this endpoint."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and hasattr(request.user, "profile") and request.user.profile.role == Profile.Role.TUTOR)
