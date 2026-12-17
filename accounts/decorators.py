from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_required(*roles):
    """Restrict a function-based view to users whose profile has an allowed role."""
    allowed = set(roles)

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.user.is_staff or request.user.is_superuser:
                if "admin" in allowed:
                    return view_func(request, *args, **kwargs)
            profile = getattr(request.user, "profile", None)
            if not profile or profile.role not in allowed:
                raise PermissionDenied("You do not have permission to access this page.")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator
