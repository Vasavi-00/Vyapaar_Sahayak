from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import BusinessProfile
from .models import EligibilityRule


class EligibilityAPITests(APITestCase):
    def setUp(self):
        call_command("seed_services", verbosity=0)
        call_command("seed_eligibility_rules", verbosity=0)

        self.user = User.objects.create_user(
            username="eligi@example.com",
            email="eligi@example.com",
            password="StrongPassword#2026",
        )
        self.profile = BusinessProfile.objects.create(
            user=self.user,
            business_name="Spice Corner",
            business_type="food",
            business_activity="Catering and bakery",
            sector_classification="services",
            state="Telangana",
            district="Hyderabad",
            approximate_investment=Decimal("500000.00"),
            employee_count=6,
            annual_turnover_range="20l_to_40l",
            food_business_subtype="catering",
            interstate_supply=False,
            online_selling=False,
            preferred_language="en",
        )
        self.client.force_authenticate(user=self.user)

    def test_seed_rules_is_idempotent(self):
        initial = EligibilityRule.objects.count()
        self.assertEqual(initial, 4)
        call_command("seed_eligibility_rules", verbosity=0)
        self.assertEqual(EligibilityRule.objects.count(), initial)

    def test_evaluate_all_services_for_complete_food_profile(self):
        resp = self.client.post("/api/eligibility/evaluate/", {}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 4)

        by_slug = {item["service_slug"]: item for item in resp.data["results"]}

        # Udyam — Micro Enterprise under S.O. 1364(E)
        self.assertEqual(by_slug["udyam-registration"]["result_status"], "potentially_applicable")
        self.assertEqual(by_slug["udyam-registration"]["classification"], "Micro Enterprise")
        self.assertEqual(by_slug["udyam-registration"]["rule_applied"]["version"], "2025.1")

        # GST — Telangana + services + ₹20L-₹40L => potentially applicable
        self.assertEqual(by_slug["gst-registration"]["result_status"], "potentially_applicable")

        # FSSAI — catering food business => potentially applicable
        self.assertEqual(by_slug["fssai-registration"]["result_status"], "potentially_applicable")

        # Shops & Establishments — always state-act verification
        self.assertEqual(
            by_slug["shops-and-establishments"]["result_status"],
            "official_verification_required",
        )

        # Persisted results returned on GET /results/
        saved = self.client.get("/api/eligibility/results/")
        self.assertEqual(saved.status_code, status.HTTP_200_OK)
        self.assertEqual(len(saved.data["results"]), 4)

    def test_missing_fields_and_non_food_cases(self):
        self.profile.business_type = "services"
        self.profile.business_activity = "IT Consulting"
        self.profile.food_business_subtype = ""
        self.profile.approximate_investment = None
        self.profile.annual_turnover_range = "below_20l"
        self.profile.interstate_supply = False
        self.profile.online_selling = False
        self.profile.save()

        resp = self.client.post("/api/eligibility/evaluate/", {}, format="json")
        by_slug = {item["service_slug"]: item for item in resp.data["results"]}

        self.assertEqual(by_slug["udyam-registration"]["result_status"], "more_information_required")
        self.assertEqual(by_slug["gst-registration"]["result_status"], "not_currently_applicable")
        self.assertEqual(by_slug["fssai-registration"]["result_status"], "not_currently_applicable")

    def test_gst_compulsory_trigger_for_online_selling(self):
        self.profile.annual_turnover_range = "below_20l"
        self.profile.online_selling = True
        self.profile.save()

        resp = self.client.post(
            "/api/eligibility/evaluate/",
            {"service_slug": "gst-registration"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 1)
        result = resp.data["results"][0]
        self.assertEqual(result["result_status"], "potentially_applicable")
        self.assertIn("online", result["reason"].lower())

    def test_udyam_above_250cr_requires_verification(self):
        self.profile.approximate_investment = Decimal("500000000.00")  # ₹50 Cr
        self.profile.annual_turnover_range = "above_250cr"
        self.profile.save()

        resp = self.client.post(
            "/api/eligibility/evaluate/",
            {"service_slug": "udyam-registration"},
            format="json",
        )
        self.assertEqual(
            resp.data["results"][0]["result_status"],
            "official_verification_required",
        )

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.get("/api/eligibility/results/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post("/api/eligibility/evaluate/", {}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
