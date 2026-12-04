from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import ActivityLog
from core.utils import log_activity, safe_next

from .decorators import role_required
from .forms import AdminSetPasswordForm, AdminUserCreateForm, RegisterForm, UserEditForm
from .models import Profile


# ---------------------------------------------------------------- user access
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = User.objects.filter(username__iexact=username).first()
        error = "Invalid username or password."

        if user is None:
            log_activity(username or "unknown", "Failed login (unknown username)")
            messages.error(request, error)
        else:
            profile, _ = Profile.objects.get_or_create(user=user)
            if profile.is_locked:
                minutes = max(1, int((profile.locked_until - timezone.now()).total_seconds() // 60) + 1)
                messages.error(
                    request,
                    f"Account locked after {settings.MAX_LOGIN_ATTEMPTS} failed attempts. "
                    f"Try again in about {minutes} minute(s) or use Forgot password.",
                )
            elif not user.check_password(password):
                profile.failed_attempts += 1
                left = settings.MAX_LOGIN_ATTEMPTS - profile.failed_attempts
                if left <= 0:
                    profile.locked_until = timezone.now() + timedelta(minutes=settings.LOCKOUT_MINUTES)
                    profile.failed_attempts = 0
                    log_activity(user.username, "Account locked after too many failed logins")
                    messages.error(
                        request,
                        f"Too many failed attempts. Account locked for {settings.LOCKOUT_MINUTES} minutes.",
                    )
                else:
                    messages.error(request, f"{error} {left} attempt(s) left before the account is locked.")
                profile.save(update_fields=["failed_attempts", "locked_until"])
            elif profile.status == "Pending":
                messages.warning(request, "Your account request is waiting for Admin approval.")
            elif not user.is_active or profile.status == "Inactive":
                messages.error(request, "This account has been deactivated. Contact the Administrator.")
            else:
                profile.unlock()
                profile.save(update_fields=["failed_attempts", "locked_until"])
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                log_activity(user, "Logged in")
                messages.success(request, f"Welcome back, {user.get_short_name() or user.username}.")
                return redirect(safe_next(request, "dashboard"))

    return render(request, "accounts/login.html", {"next": request.GET.get("next", "")})


def logout_view(request):
    if request.user.is_authenticated:
        log_activity(request.user, "Logged out")
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("accounts:login")


def register(request):
    """New user request -> validate -> send for Admin approval."""
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user = User.objects.create_user(
            username=d["username"], email=d["email"], password=d["password1"], first_name=d["full_name"]
        )
        user.is_active = False
        user.save(update_fields=["is_active"])
        profile = user.profile
        profile.role = d["requested_role"]
        profile.status = "Pending"
        profile.save()
        log_activity(user.username, f"Requested a {d['requested_role']} account")
        messages.success(request, "Request sent. You can log in after the Administrator approves it.")
        return redirect("accounts:login")
    return render(request, "accounts/register.html", {"form": form})


# --------------------------------------------------------------- admin module
@role_required()
def user_list(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    profiles = Profile.objects.select_related("user").order_by("user__username")
    if q:
        profiles = profiles.filter(
            Q(user__username__icontains=q) | Q(user__first_name__icontains=q) | Q(user__email__icontains=q)
        )
    if status:
        profiles = profiles.filter(status=status)
    pending = Profile.objects.filter(status="Pending").count()
    return render(request, "accounts/user_list.html", {"profiles": profiles, "q": q, "status": status, "pending": pending})


@role_required()
def user_create(request):
    form = AdminUserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user = User.objects.create_user(
            username=d["username"], email=d["email"], password=d["password1"], first_name=d["full_name"]
        )
        profile = user.profile
        profile.role = d["requested_role"]
        profile.status = "Active"
        profile.save()
        log_activity(request.user, f"Created {profile.role} user: {user.username}")
        messages.success(request, f"User {user.username} created.")
        return redirect("accounts:user_list")
    return render(
        request,
        "generic_form.html",
        {"form": form, "title": "Create user", "subtitle": "Passwords are stored encrypted (hashed).",
         "back_url": "accounts:user_list", "submit_label": "Create user"},
    )


@role_required()
def user_edit(request, pk):
    user = get_object_or_404(User, pk=pk)
    profile, _ = Profile.objects.get_or_create(user=user)
    initial = {"full_name": user.first_name, "email": user.email, "role": profile.role, "status": profile.status}
    form = UserEditForm(request.POST or None, initial=initial, user=user)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        if user.pk == request.user.pk and (d["status"] != "Active" or d["role"] != "Admin"):
            messages.error(request, "You cannot demote or deactivate your own account.")
        else:
            user.first_name, user.email = d["full_name"], d["email"]
            user.is_active = d["status"] == "Active"
            user.save()
            profile.role, profile.status = d["role"], d["status"]
            if d["status"] == "Active":
                profile.unlock()
            profile.save()
            log_activity(request.user, f"Updated user {user.username}: role={d['role']}, status={d['status']}")
            messages.success(request, "User updated.")
            return redirect("accounts:user_list")
    return render(
        request,
        "generic_form.html",
        {"form": form, "title": f"Edit {user.username}", "subtitle": "Assign role and activate / deactivate.",
         "back_url": "accounts:user_list", "submit_label": "Apply change"},
    )


@role_required()
@require_POST
def user_status(request, pk, action):
    """approve / activate / deactivate."""
    user = get_object_or_404(User, pk=pk)
    profile, _ = Profile.objects.get_or_create(user=user)
    if action in ("approve", "activate"):
        user.is_active = True
        user.save(update_fields=["is_active"])
        profile.status = "Active"
        profile.unlock()
        profile.save()
        verb = "Approved" if action == "approve" else "Activated"
        log_activity(request.user, f"{verb} user: {user.username}")
        messages.success(request, f"{user.username} is now active.")
    elif action == "deactivate":
        if user.pk == request.user.pk:
            messages.error(request, "You cannot deactivate your own account.")
        else:
            user.is_active = False
            user.save(update_fields=["is_active"])
            profile.status = "Inactive"
            profile.save(update_fields=["status"])
            log_activity(request.user, f"Deactivated user: {user.username}")
            messages.success(request, f"{user.username} deactivated.")
    return redirect("accounts:user_list")


@role_required()
def user_password(request, pk):
    user = get_object_or_404(User, pk=pk)
    form = AdminSetPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user.set_password(form.cleaned_data["password1"])
        user.save()
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.unlock()
        profile.save()
        log_activity(request.user, f"Reset password for {user.username}")
        messages.success(request, f"Password reset for {user.username}.")
        return redirect("accounts:user_list")
    return render(
        request,
        "generic_form.html",
        {"form": form, "title": f"Reset password — {user.username}", "subtitle": "The password is saved encrypted.",
         "back_url": "accounts:user_list", "submit_label": "Reset password"},
    )


@role_required()
def activity_log(request):
    q = request.GET.get("q", "").strip()
    logs = ActivityLog.objects.all()
    if q:
        logs = logs.filter(Q(username__icontains=q) | Q(action__icontains=q))
    page = Paginator(logs, 40).get_page(request.GET.get("page"))
    return render(request, "accounts/activity_log.html", {"page": page, "q": q})
