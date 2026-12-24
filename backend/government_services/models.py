from django.db import models


class GovernmentService(models.Model):
    CATEGORY_CHOICES = [
        ("registration", "Business Registration"),
        ("tax", "Tax Registration"),
        ("licensing", "Licensing & Approvals"),
        ("labor", "Labor & Workplace"),
        ("scheme", "Schemes & Subsidies"),
        ("other", "Other"),
    ]

    AVAILABILITY_CHOICES = [
        ("available", "Available"),
        ("coming_soon", "Coming Soon"),
        ("disabled", "Disabled"),
    ]

    slug = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=200)
    name_hi = models.CharField(max_length=200, blank=True, default="")
    name_te = models.CharField(max_length=200, blank=True, default="")

    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="registration")
    short_description = models.TextField()
    short_description_hi = models.TextField(blank=True, default="")
    short_description_te = models.TextField(blank=True, default="")
    detailed_description = models.TextField(blank=True, default="")

    applicable_categories = models.JSONField(default=list, blank=True)
    eligibility_summary = models.TextField(blank=True, default="")
    required_information = models.JSONField(default=list, blank=True)
    step_by_step_guide = models.JSONField(default=list, blank=True)

    fees_info = models.CharField(
        max_length=255,
        blank=True,
        default="Verify current official fee on the government portal.",
    )
    processing_info = models.CharField(
        max_length=255,
        blank=True,
        default="Timelines vary; check official portal status updates.",
    )
    official_portal_url = models.URLField(max_length=500)

    availability_status = models.CharField(
        max_length=20,
        choices=AVAILABILITY_CHOICES,
        default="available",
    )
    is_featured = models.BooleanField(default=False)
    last_verified_date = models.DateField(null=True, blank=True)
    verification_notes = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "name"]
        indexes = [
            models.Index(fields=["availability_status", "category"]),
        ]

    def __str__(self):
        return self.name


class ServiceSource(models.Model):
    SOURCE_TYPES = [
        ("official_portal", "Official Portal"),
        ("notification", "Official Notification"),
        ("act_rule", "Act / Rules"),
        ("faq", "Official FAQ"),
        ("guideline", "Government Guideline"),
    ]

    service = models.ForeignKey(
        GovernmentService,
        on_delete=models.CASCADE,
        related_name="sources",
    )
    title = models.CharField(max_length=200)
    url = models.URLField(max_length=500)
    source_type = models.CharField(
        max_length=30,
        choices=SOURCE_TYPES,
        default="official_portal",
    )
    last_verified_date = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.service.name} — {self.title}"


class DocumentRequirement(models.Model):
    REQUIREMENT_TYPES = [
        ("mandatory", "Mandatory"),
        ("conditional", "Conditional"),
    ]

    service = models.ForeignKey(
        GovernmentService,
        on_delete=models.CASCADE,
        related_name="document_requirements",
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
    accepted_formats = models.CharField(
        max_length=150,
        blank=True,
        default="Verify on official portal (commonly PDF/JPG)",
    )
    instructions = models.TextField(blank=True, default="")
    is_sensitive = models.BooleanField(
        default=False,
        help_text="True for identity/tax IDs that must never be pasted into AI chat.",
    )
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        return f"{self.service.name} — {self.name}"
