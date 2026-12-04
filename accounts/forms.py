from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from core.forms import BootstrapMixin

from .models import Profile


class PasswordPairMixin:
    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        elif p1:
            try:
                validate_password(p1)
            except ValidationError as exc:
                self.add_error("password1", exc)
        return data


class RegisterForm(PasswordPairMixin, BootstrapMixin, forms.Form):
    """New user request: name, e-mail, requested role -> validate -> Admin approval."""

    full_name = forms.CharField(max_length=100)
    email = forms.EmailField()
    username = forms.CharField(max_length=150)
    requested_role = forms.ChoiceField(
        choices=[("Staff", "Staff"), ("Manager", "Inventory Manager")], label="Requested role"
    )
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("This username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this e-mail already exists.")
        return email


class AdminUserCreateForm(RegisterForm):
    """Step 1.3 / 1.4: enter user details, username must be unique."""

    requested_role = forms.ChoiceField(choices=Profile.ROLE_CHOICES, label="Role")


class UserEditForm(BootstrapMixin, forms.Form):
    full_name = forms.CharField(max_length=100, required=False)
    email = forms.EmailField()
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    status = forms.ChoiceField(choices=Profile.STATUS_CHOICES)

    def __init__(self, *args, user=None, **kwargs):
        self.target = user
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.target.pk).exists():
            raise ValidationError("Another account already uses this e-mail.")
        return email


class AdminSetPasswordForm(PasswordPairMixin, BootstrapMixin, forms.Form):
    password1 = forms.CharField(label="New password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm new password", widget=forms.PasswordInput)
