from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect

from .utils import get_role


def role_required(*roles):
    """Role based access control. Admin always has full access to every module."""
    allowed = set(roles) | {"Admin"}

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if get_role(request.user) not in allowed:
                messages.error(request, "You do not have permission to open that module.")
                return redirect("dashboard")
            return view(request, *args, **kwargs)

        return wrapper

    return decorator
