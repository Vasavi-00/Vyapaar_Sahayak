from django.contrib.auth.models import User
from django.db import models


class BusinessProfile(models.Model):
    ROLE_CHOICES = [
        ("business_owner", "Business Owner"),
        ("admin", "Administrator"),
    ]

    BUSINESS_TYPES = [
        ("manufacturing", "Manufacturing"),
        ("trading", "Trading"),
        ("services", "Services"),
        ("retail", "Retail"),
        ("food", "Food Business"),
        ("other", "Other"),
    ]

    SECTOR_CHOICES = [
        ("manufacturing", "Manufacturing"),
        ("trading", "Trading"),
        ("services", "Services"),
    ]

    ESTABLISHMENT_STATUS_CHOICES = [
        ("planning", "Planning to Start"),
        ("newly_started", "Newly Started (Under 1 Year)"),
        ("existing", "Existing / Operating"),
    ]

    TURNOVER_RANGES = [
        ("below_20l", "Below ₹20 Lakh"),
        ("20l_to_40l", "₹20 Lakh – ₹40 Lakh"),
        ("40l_to_1_5cr", "₹40 Lakh – ₹1.5 Crore"),
        ("1_5cr_to_5cr", "₹1.5 Crore – ₹5 Crore"),
        ("5cr_to_50cr", "₹5 Crore – ₹50 Crore"),
        ("50cr_to_250cr", "₹50 Crore – ₹250 Crore"),
        ("above_250cr", "Above ₹250 Crore"),
    ]

    FOOD_SUBTYPES = [
        ("not_applicable", "Not Applicable"),
        ("petty_retail", "Petty Retailer / Hawker / Small Stall"),
        ("home_based", "Home-Based Food Business"),
        ("restaurant", "Restaurant / Cafe / Eatery"),
        ("catering", "Catering Service"),
        ("manufacturing", "Food Manufacturing / Processing"),
        ("wholesale_distribution", "Wholesale / Distribution / Storage"),
    ]

    LANGUAGES = [
        ("en", "English"),
        ("hi", "Hindi"),
        ("te", "Telugu"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="business_profile",
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="business_owner",
    )

    # Core details
    business_name = models.CharField(max_length=200)
    business_type = models.CharField(max_length=30, choices=BUSINESS_TYPES)
    business_activity = models.CharField(max_length=255, blank=True, default="")
    sector_classification = models.CharField(
        max_length=20,
        choices=SECTOR_CHOICES,
        blank=True,
        default="",
    )
    state = models.CharField(max_length=100)
    district = models.CharField(max_length=100)

    # Scale & establishment details (collected progressively)
    establishment_status = models.CharField(
        max_length=20,
        choices=ESTABLISHMENT_STATUS_CHOICES,
        blank=True,
        default="",
    )
    approximate_investment = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Approximate investment in plant, machinery, or equipment (INR).",
    )
    employee_count = models.PositiveIntegerField(null=True, blank=True)
    annual_turnover_range = models.CharField(
        max_length=25,
        choices=TURNOVER_RANGES,
        blank=True,
        default="",
    )
    establishment_date = models.DateField(null=True, blank=True)

    # Operational indicators for eligibility checks
    interstate_supply = models.BooleanField(null=True, blank=True)
    online_selling = models.BooleanField(null=True, blank=True)
    food_business_subtype = models.CharField(
        max_length=30,
        choices=FOOD_SUBTYPES,
        blank=True,
        default="",
    )

    preferred_language = models.CharField(
        max_length=5,
        choices=LANGUAGES,
        default="en",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_admin_user(self):
        return (
            self.role == "admin"
            or self.user.is_staff
            or self.user.is_superuser
        )

    def get_completion_summary(self):
        """Return completion percentage and progressive missing-field prompts."""
        tracked_fields = [
            {
                "field": "business_name",
                "label": "Business name",
                "input_type": "text",
                "question": "What is the name of your business?",
                "filled": bool(self.business_name and self.business_name.strip()),
            },
            {
                "field": "business_type",
                "label": "Business type",
                "input_type": "select",
                "question": "Which category best describes your business?",
                "options": [{"value": k, "label": v} for k, v in self.BUSINESS_TYPES],
                "filled": bool(self.business_type),
            },
            {
                "field": "state",
                "label": "State",
                "input_type": "text",
                "question": "In which Indian state will your business operate?",
                "filled": bool(self.state and self.state.strip()),
            },
            {
                "field": "district",
                "label": "District",
                "input_type": "text",
                "question": "Which district is your business located in?",
                "filled": bool(self.district and self.district.strip()),
            },
            {
                "field": "business_activity",
                "label": "Business activity",
                "input_type": "text",
                "question": "Briefly describe what your business sells, makes, or offers.",
                "placeholder": "e.g., Bakery and catering, wholesale garments, IT consulting",
                "filled": bool(self.business_activity and self.business_activity.strip()),
            },
            {
                "field": "sector_classification",
                "label": "Sector classification",
                "input_type": "select",
                "question": "Is your business primarily Manufacturing, Trading, or Services?",
                "options": [{"value": k, "label": v} for k, v in self.SECTOR_CHOICES],
                "filled": bool(self.sector_classification),
            },
            {
                "field": "establishment_status",
                "label": "Establishment status",
                "input_type": "select",
                "question": "What is the current status of your business?",
                "options": [
                    {"value": k, "label": v}
                    for k, v in self.ESTABLISHMENT_STATUS_CHOICES
                ],
                "filled": bool(self.establishment_status),
            },
            {
                "field": "approximate_investment",
                "label": "Approximate investment (₹)",
                "input_type": "number",
                "question": "What is your approximate investment in plant, machinery, or equipment (in INR)?",
                "placeholder": "e.g., 500000",
                "filled": self.approximate_investment is not None,
            },
            {
                "field": "employee_count",
                "label": "Employee count",
                "input_type": "number",
                "question": "How many employees work (or will work) in your business?",
                "placeholder": "e.g., 5",
                "filled": self.employee_count is not None,
            },
            {
                "field": "annual_turnover_range",
                "label": "Annual turnover range",
                "input_type": "select",
                "question": "What is your expected or current annual turnover range?",
                "options": [{"value": k, "label": v} for k, v in self.TURNOVER_RANGES],
                "filled": bool(self.annual_turnover_range),
            },
        ]

        if self.establishment_status in {"newly_started", "existing"}:
            tracked_fields.append(
                {
                    "field": "establishment_date",
                    "label": "Establishment date",
                    "input_type": "date",
                    "question": "When was your business established?",
                    "filled": self.establishment_date is not None,
                }
            )

        is_food = self.business_type == "food" or any(
            kw in (self.business_activity or "").lower()
            for kw in ("food", "restaurant", "bakery", "catering", "cafe", "sweet", "hotel", "dairy")
        )
        if is_food:
            tracked_fields.append(
                {
                    "field": "food_business_subtype",
                    "label": "Food business category",
                    "input_type": "select",
                    "question": "What specific type of food business are you running?",
                    "options": [{"value": k, "label": v} for k, v in self.FOOD_SUBTYPES],
                    "filled": bool(self.food_business_subtype),
                }
            )

        total = len(tracked_fields)
        filled_count = sum(1 for item in tracked_fields if item["filled"])
        percentage = round((filled_count / total) * 100) if total else 0
        missing_fields = [
            {k: v for k, v in item.items() if k != "filled"}
            for item in tracked_fields
            if not item["filled"]
        ]

        return {
            "completion_percentage": percentage,
            "filled_count": filled_count,
            "total_count": total,
            "missing_fields": missing_fields,
            "next_question": missing_fields[0] if missing_fields else None,
        }

    def get_recommended_services(self):
        """
        Provide transparent, preliminary service recommendations.
        NOTE: These are discovery hints, not confirmed legal determinations.
        """
        activity_lower = (self.business_activity or "").lower()
        is_food = self.business_type == "food" or any(
            kw in activity_lower
            for kw in ("food", "restaurant", "bakery", "catering", "cafe", "sweet", "dairy", "grocery")
        )
        high_turnover = self.annual_turnover_range in {
            "20l_to_40l",
            "40l_to_1_5cr",
            "1_5cr_to_5cr",
            "5cr_to_50cr",
            "50cr_to_250cr",
            "above_250cr",
        }

        recommendations = [
            {
                "slug": "udyam-registration",
                "name": "Udyam Registration",
                "priority": "high" if self.annual_turnover_range != "above_250cr" else "medium",
                "relevance": (
                    "Recommended to review"
                    if self.approximate_investment is not None and self.annual_turnover_range
                    else "Complete investment & turnover to verify"
                ),
                "reason": (
                    "MSME registration helps eligible enterprises access government schemes, "
                    "priority lending, and subsidies. Official verification is required."
                ),
                "official_url": "https://udyamregistration.gov.in/",
            },
            {
                "slug": "gst-registration",
                "name": "GST Registration",
                "priority": "high" if (high_turnover or self.interstate_supply or self.online_selling) else "medium",
                "relevance": (
                    "Potentially applicable"
                    if (high_turnover or self.interstate_supply or self.online_selling)
                    else "More information required"
                ),
                "reason": (
                    "Applicability depends on turnover thresholds, state category, "
                    "interstate supplies, and e-commerce sales."
                ),
                "official_url": "https://www.gst.gov.in/",
            },
        ]

        if is_food:
            recommendations.append(
                {
                    "slug": "fssai-registration",
                    "name": "FSSAI Registration & Licensing",
                    "priority": "high",
                    "relevance": "Potentially applicable",
                    "reason": (
                        "Food businesses generally require FSSAI registration or licensing "
                        "based on business category and scale."
                    ),
                    "official_url": "https://www.fssai.gov.in/",
                }
            )

        recommendations.append(
            {
                "slug": "shops-and-establishments",
                "name": "Shops and Establishments Registration",
                "priority": "medium" if self.state else "low",
                "relevance": (
                    f"Verify rules for {self.state}"
                    if self.state
                    else "State required for verification"
                ),
                "reason": (
                    "State-specific labor registration generally applies to commercial "
                    "establishments, shops, offices, and certain workplaces."
                ),
                "official_url": "https://www.india.gov.in/",
            }
        )

        return recommendations

    def __str__(self):
        return self.business_name
