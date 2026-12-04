from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class Profile(models.Model):
    ROLE_CHOICES = [("Admin", "Administrator"), ("Manager", "Inventory Manager"), ("Staff", "Staff")]
    STATUS_CHOICES = [("Active", "Active"), ("Pending", "Pending approval"), ("Inactive", "Deactivated")]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="Staff")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Active")
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

    @property
    def is_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())

    def unlock(self):
        self.failed_attempts = 0
        self.locked_until = None


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(
            user=instance, defaults={"role": "Admin" if instance.is_superuser else "Staff"}
        )
