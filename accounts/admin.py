from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "status", "failed_attempts", "locked_until")
    list_filter = ("role", "status")
