from django.conf import settings
from django.db import models

class Profile(models.Model):
    class Role(models.TextChoices):
        OWNER = "OWNER", "Administrateur"
        SELLER = "SELLER", "Vendeur"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=16, unique=True, null=True, blank=True)
    role = models.CharField(max_length=12, choices=Role.choices)
    permissions = models.JSONField(default=list, blank=True)
    session_version = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['role'], condition=models.Q(role='OWNER'), name='accounts_single_owner')]

class Shop(models.Model):
    name = models.CharField(max_length=120, default="QuincaPro")
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=240, blank=True)
    email = models.EmailField(blank=True)
    nif = models.CharField(max_length=60, blank=True)
    rccm = models.CharField(max_length=60, blank=True)
    slogan = models.CharField(max_length=160, blank=True)

class AttemptBucket(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    window_started = models.DateTimeField()
    count = models.PositiveIntegerField(default=0)

class SecurityEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=40)
    target = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
