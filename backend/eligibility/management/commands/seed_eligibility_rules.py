from datetime import date

from django.core.management.base import BaseCommand

from eligibility.models import EligibilityRule
from government_services.models import GovernmentService

VERIFIED_DATE = date(2026, 12, 1)

RULES_SEED = [
    {
        "service_slug": "udyam-registration",
        "rule_code": "UDYAM_MSME_COMPOSITE",
        "name": "MSME Composite Investment & Turnover Criteria (S.O. 1364(E))",
        "version": "2025.1",
        "description": (
            "Applies revised Ministry of MSME composite limits notified via S.O. 1364(E) "
            "(effective April 1, 2025): Micro (≤₹2.5 Cr inv / ≤₹10 Cr turnover), "
            "Small (≤₹25 Cr inv / ≤₹100 Cr turnover), Medium (≤₹125 Cr inv / ≤₹500 Cr turnover)."
        ),
        "parameters": {
            "micro_investment_max": 25000000,
            "micro_turnover_max": 100000000,
            "small_investment_max": 250000000,
            "small_turnover_max": 1000000000,
            "medium_investment_max": 1250000000,
            "medium_turnover_max": 5000000000,
        },
        "source_label": "Ministry of MSME Notification S.O. 1364(E) / Udyam Portal",
        "source_url": "https://udyamregistration.gov.in/",
        "last_verified_date": VERIFIED_DATE,
    },
    {
        "service_slug": "gst-registration",
        "rule_code": "GST_THRESHOLD_AND_COMPULSORY",
        "name": "GST Turnover Threshold & Compulsory Trigger Check",
        "version": "1.0",
        "description": (
            "Flags compulsory GST scenarios (interstate taxable supplies, e-commerce selling) "
            "and indicative turnover threshold bands across regular and special-category states."
        ),
        "parameters": {
            "special_category_states": [
                "Manipur",
                "Mizoram",
                "Nagaland",
                "Tripura",
                "Arunachal Pradesh",
                "Meghalaya",
                "Sikkim",
                "Uttarakhand",
                "Puducherry",
                "Telangana",
            ],
        },
        "source_label": "Official GST Portal (CBIC / Government of India)",
        "source_url": "https://www.gst.gov.in/",
        "last_verified_date": VERIFIED_DATE,
    },
    {
        "service_slug": "fssai-registration",
        "rule_code": "FSSAI_FBO_CATEGORY",
        "name": "FSSAI Food Business Operator (FBO) Applicability Rule",
        "version": "1.0",
        "description": (
            "Identifies whether a business engages in food handling/manufacturing/catering/"
            "retail activities and prompts category-based verification on FoSCoS."
        ),
        "parameters": {},
        "source_label": "FSSAI / FoSCoS Compliance Portal",
        "source_url": "https://foscos.fssai.gov.in/",
        "last_verified_date": VERIFIED_DATE,
    },
    {
        "service_slug": "shops-and-establishments",
        "rule_code": "SHOPS_STATE_ACT_REVIEW",
        "name": "State Shops & Establishments Act Review",
        "version": "1.0",
        "description": (
            "Requires state-level verification because applicability, exemptions, fees, "
            "and filing deadlines vary across Indian states and union territories."
        ),
        "parameters": {},
        "source_label": "India National Portal — State Labour Services",
        "source_url": "https://www.india.gov.in/",
        "last_verified_date": VERIFIED_DATE,
    },
]


class Command(BaseCommand):
    help = "Seed versioned eligibility rules idempotently."

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for entry in RULES_SEED:
            service = GovernmentService.objects.filter(slug=entry["service_slug"]).first()
            if service is None:
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipping rule {entry['rule_code']}: service '{entry['service_slug']}' not found. Run seed_services first."
                    )
                )
                continue

            _, created = EligibilityRule.objects.update_or_create(
                rule_code=entry["rule_code"],
                version=entry["version"],
                defaults={
                    "service": service,
                    "name": entry["name"],
                    "description": entry["description"],
                    "parameters": entry["parameters"],
                    "source_label": entry["source_label"],
                    "source_url": entry["source_url"],
                    "last_verified_date": entry["last_verified_date"],
                    "is_active": True,
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded eligibility rules successfully: {created_count} created, {updated_count} updated."
            )
        )
