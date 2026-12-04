from django.conf import settings
from django.db import models


class ActivityLog(models.Model):
    """Who did what and when (flowchart step 1.7)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="activity"
    )
    username = models.CharField(max_length=150, default="System")
    action = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.username}: {self.action}"
