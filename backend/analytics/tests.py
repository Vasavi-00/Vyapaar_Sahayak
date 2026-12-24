from django.contrib.auth.models import User
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import BusinessProfile
from eligibility.models import EligibilityRule
from government_services.models import GovernmentService
from .models import AuditLog


class AnalyticsAdminAPITests(APITestCase):
    def setUp(self):
        call_command("seed_services", verbosity=0)
        call_command("seed_eligibility_rules", verbosity=0)

        self.owner = User.objects.create_user(
            username="owner_panel@example.com",
            email="owner_panel@example.com",
            password="StrongPassword#2026",
        )
        BusinessProfile.objects.create(
            user=self.owner,
            business_name="Owner Shop",
            business_type="retail",
            state="Andhra Pradesh",
            district="Vijayawada",
            role="business_owner",
        )

        self.admin = User.objects.create_user(
            username="admin_panel@example.com",
            email="admin_panel@example.com",
            password="StrongPassword#2026",
            is_staff=True,
        )

    def test_business_owner_denied_admin_access_and_can_submit_feedback(self):
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(
            self.client.get("/api/admin-panel/overview/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get("/api/admin-panel/users/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get("/api/admin-panel/services/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get("/api/admin-panel/feedback/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        fb = self.client.post(
            "/api/admin-panel/feedback/",
            {"category": "voice", "rating": 5, "message": "Telugu support is very helpful!"},
            format="json",
        )
        self.assertEqual(fb.status_code, status.HTTP_201_CREATED)

    def test_admin_overview_updates_and_audit_logs(self):
        self.client.force_authenticate(user=self.admin)

        overview = self.client.get("/api/admin-panel/overview/")
        self.assertEqual(overview.status_code, status.HTTP_200_OK)
        self.assertEqual(overview.data["metrics"]["total_users"], 2)

        svc = GovernmentService.objects.get(slug="udyam-registration")
        svc_patch = self.client.patch(
            f"/api/admin-panel/services/{svc.id}/",
            {"verification_notes": "Re-verified portal link."},
            format="json",
        )
        self.assertEqual(svc_patch.status_code, status.HTTP_200_OK)

        rule = EligibilityRule.objects.first()
        rule_patch = self.client.patch(
            f"/api/admin-panel/rules/{rule.id}/",
            {"version": "2025.2"},
            format="json",
        )
        self.assertEqual(rule_patch.status_code, status.HTTP_200_OK)

        logs = self.client.get("/api/admin-panel/audit-logs/")
        self.assertEqual(logs.status_code, status.HTTP_200_OK)
        self.assertEqual(AuditLog.objects.count(), 2)
