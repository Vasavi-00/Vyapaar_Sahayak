from django.contrib.auth.models import User
from django.db import models

from government_services.models import GovernmentService


class Application(models.Model):
    STATUS_CHOICES = [
        ("not_started", "Not Started"),
        ("information_required", "Information Required"),
        ("eligibility_review", "Eligibility Review"),
        ("documents_pending", "Documents Pending"),
        ("ready_for_submission", "Ready for Submission"),
        ("submitted_externally", "Submitted Externally"),
        ("awaiting_response", "Awaiting Response"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("closed", "Closed"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    service = models.ForeignKey(
        GovernmentService,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="not_started",
    )
    completed_steps = models.JSONField(default=list, blank=True)
    draft_data = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True, default="")
    external_reference = models.CharField(
        max_length=120,
        blank=True,
        default="",
        help_text="Optional reference ID manually recorded by the user after applying on the official portal.",
    )
    submitted_externally_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "service"],
                name="unique_user_service_application",
            )
        ]

    def __str__(self):
        return f"{self.user.username} — {self.service.name} ({self.get_status_display()})"
