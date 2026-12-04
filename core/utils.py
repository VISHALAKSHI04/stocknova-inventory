from django.utils.http import url_has_allowed_host_and_scheme

from .models import ActivityLog


def log_activity(user, action):
    """user may be a User, a plain username string, or None."""
    if user is not None and hasattr(user, "is_authenticated"):
        if user.is_authenticated:
            ActivityLog.objects.create(user=user, username=user.get_username(), action=action[:255])
            return
        user = None
    ActivityLog.objects.create(username=str(user) if user else "System", action=action[:255])


def safe_next(request, default):
    nxt = request.GET.get("next") or request.POST.get("next")
    if nxt and url_has_allowed_host_and_scheme(
        nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return nxt
    return default
