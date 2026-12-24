from django.contrib.auth.models import User
from django.db import models


class AuditLog(models.Model):
    actor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=80)
    target_type = models.CharField(max_length=80)
    target_id = models.CharField(max_length=80, blank=True, default="")
    summary = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.action} on {self.target_type}#{self.target_id}"


class UserFeedback(models.Model):
    CATEGORY_CHOICES = [
        ("general", "General Feedback"),
        ("accuracy", "Information Accuracy"),
        ("voice", "Voice Assistant"),
        ("bug", "Bug Report"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="feedback_entries",
    )
    category = models.CharField(
        max_length=25,
        choices=CATEGORY_CHOICES,
        default="general",
    )
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.category} ({self.created_at.date()})"
