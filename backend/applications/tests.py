from django.contrib.auth.models import User
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from documents.models import DocumentChecklist
from notifications.models import Notification


class ApplicationsAPITests(APITestCase):
    def setUp(self):
        call_command("seed_services", verbosity=0)
        self.user = User.objects.create_user(
            username="apps@example.com",
            email="apps@example.com",
            password="StrongPassword#2026",
        )
        self.other = User.objects.create_user(
            username="other_apps@example.com",
            email="other_apps@example.com",
            password="StrongPassword#2026",
        )
        self.client.force_authenticate(user=self.user)

    def test_start_update_external_reference_and_isolation(self):
        created = self.client.post(
            "/api/applications/",
            {"service_slug": "udyam-registration"},
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        app_id = created.data["id"]

        # Auto-linked checklist and notification created
        self.assertEqual(DocumentChecklist.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.user).count(), 1)

        # Update steps, status to submitted_externally, and record external reference
        updated = self.client.patch(
            f"/api/applications/{app_id}/",
            {
                "status": "submitted_externally",
                "completed_steps": [1, 2, 3],
                "external_reference": "UDYAM-TS-00-0012345",
                "notes": "Submitted on udyamregistration.gov.in",
            },
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["external_reference"], "UDYAM-TS-00-0012345")
        self.assertIsNotNone(updated.data["submitted_externally_at"])
        self.assertEqual(updated.data["progress"]["completed_steps_count"], 3)
        self.assertEqual(Notification.objects.filter(user=self.user).count(), 2)

        # Cross-user isolation
        self.client.force_authenticate(user=self.other)
        self.assertEqual(
            self.client.get(f"/api/applications/{app_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"/api/applications/{app_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
