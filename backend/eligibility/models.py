from django.contrib.auth.models import User
from django.db import models

from government_services.models import GovernmentService


class EligibilityRule(models.Model):
    service = models.ForeignKey(
        GovernmentService,
        on_delete=models.CASCADE,
        related_name="eligibility_rules",
    )
    rule_code = models.CharField(max_length=60)
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=30, default="1.0")
    description = models.TextField(blank=True, default="")
    parameters = models.JSONField(
        default=dict,
        blank=True,
        help_text="Structured thresholds and rule parameters (editable without code changes).",
    )
    source_label = models.CharField(max_length=255)
    source_url = models.URLField(max_length=500)
    last_verified_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["service__name", "-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["rule_code", "version"],
                name="unique_rule_code_version",
            )
        ]

    def __str__(self):
        return f"{self.name} (v{self.version})"


class EligibilityEvaluation(models.Model):
    RESULT_STATUS_CHOICES = [
        ("potentially_applicable", "Potentially Applicable"),
        ("not_currently_applicable", "Not Currently Applicable"),
        ("more_information_required", "More Information Required"),
        ("official_verification_required", "Official Verification Required"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="eligibility_evaluations",
    )
    service = models.ForeignKey(
        GovernmentService,
        on_delete=models.CASCADE,
        related_name="eligibility_evaluations",
    )
    rule = models.ForeignKey(
        EligibilityRule,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evaluations",
    )
    result_status = models.CharField(max_length=35, choices=RESULT_STATUS_CHOICES)
    classification = models.CharField(max_length=120, blank=True, default="")
    reason = models.TextField()
    relevant_business_info = models.JSONField(default=dict, blank=True)
    missing_fields = models.JSONField(default=list, blank=True)
    evaluated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["service__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "service"],
                name="unique_user_service_evaluation",
            )
        ]

    def __str__(self):
        return f"{self.user.username} — {self.service.name}: {self.result_status}"
