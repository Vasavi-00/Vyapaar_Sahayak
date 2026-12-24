import os
import uuid

from django.contrib.auth.models import User
from django.db import models

from government_services.models import DocumentRequirement, GovernmentService


def checklist_upload_path(instance, filename):
    """Store uploaded supporting files under a randomized, non-guessable path."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in {".pdf", ".jpg", ".jpeg", ".png"}:
        ext = ".bin"
    return (
        f"checklists/user_{instance.checklist.user_id}/"
        f"checklist_{instance.checklist_id}/{uuid.uuid4().hex}{ext}"
    )


class DocumentChecklist(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="document_checklists",
    )
    service = models.ForeignKey(
        GovernmentService,
        on_delete=models.CASCADE,
        related_name="user_checklists",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "service"],
                name="unique_user_service_checklist",
            )
        ]

    def get_completion_summary(self):
        items = list(self.items.all())
        total = len(items)
        completed = sum(1 for item in items if item.is_completed)
        percentage = round((completed / total) * 100) if total else 0
        return {
            "total_count": total,
            "completed_count": completed,
            "pending_count": total - completed,
            "completion_percentage": percentage,
        }

    def __str__(self):
        return f"{self.user.username} — {self.service.name} Checklist"


class ChecklistItem(models.Model):
    REQUIREMENT_TYPES = [
        ("mandatory", "Mandatory"),
        ("conditional", "Conditional"),
    ]

    checklist = models.ForeignKey(
        DocumentChecklist,
        on_delete=models.CASCADE,
        related_name="items",
    )
    document_requirement = models.ForeignKey(
        DocumentRequirement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checklist_items",
    )
    name = models.CharField(max_length=200)
    name_hi = models.CharField(max_length=200, blank=True, default="")
    name_te = models.CharField(max_length=200, blank=True, default="")
    reason = models.TextField()
    requirement_type = models.CharField(
        max_length=15,
        choices=REQUIREMENT_TYPES,
        default="mandatory",
    )
    condition_description = models.CharField(max_length=255, blank=True, default="")
    accepted_formats = models.CharField(max_length=150, blank=True, default="")
    instructions = models.TextField(blank=True, default="")
    is_sensitive = models.BooleanField(default=False)
    is_completed = models.BooleanField(default=False)
    notes = models.TextField(blank=True, default="")
    uploaded_file = models.FileField(
        upload_to=checklist_upload_path,
        null=True,
        blank=True,
    )
    original_filename = models.CharField(max_length=255, blank=True, default="")
    uploaded_at = models.DateTimeField(null=True, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        status_mark = "done" if self.is_completed else "pending"
        return f"{self.name} ({status_mark})"
