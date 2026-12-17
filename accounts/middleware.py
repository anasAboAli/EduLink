from datetime import datetime, timedelta
from django.utils import timezone

class UserActivityMiddleware:
    """Persist authenticated users' last activity at most once every five minutes."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.path.startswith("/static/"):
            now = timezone.now()
            last_touch = request.session.get("_profile_activity_touch")
            should_touch = True
            if last_touch:
                try:
                    last_touch_dt = datetime.fromisoformat(last_touch)
                    should_touch = now - last_touch_dt >= timedelta(minutes=5)
                except (TypeError, ValueError):
                    should_touch = True
            if should_touch:
                profile = getattr(request.user, "profile", None)
                if profile:
                    profile.last_activity = now
                    profile.save(update_fields=["last_activity"])
                request.session["_profile_activity_touch"] = now.isoformat()
        return self.get_response(request)
