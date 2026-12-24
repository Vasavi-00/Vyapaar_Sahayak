from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APITestCase

from .models import GovernmentService


class GovernmentServicesAPITests(APITestCase):
    def setUp(self):
        call_command("seed_services", verbosity=0)

    def test_seed_is_idempotent(self):
        initial_count = GovernmentService.objects.count()
        self.assertGreaterEqual(initial_count, 4)
        call_command("seed_services", verbosity=0)
        self.assertEqual(GovernmentService.objects.count(), initial_count)

    def test_list_and_filter_services(self):
        resp = self.client.get("/api/services/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(resp.data["count"], 4)

        available = self.client.get("/api/services/?status=available")
        self.assertEqual(available.status_code, status.HTTP_200_OK)
        self.assertEqual(available.data["count"], 4)

        search = self.client.get("/api/services/?search=FSSAI")
        self.assertEqual(search.status_code, status.HTTP_200_OK)
        self.assertEqual(search.data["results"][0]["slug"], "fssai-registration")

        tax = self.client.get("/api/services/?category=tax")
        slugs = [item["slug"] for item in tax.data["results"]]
        self.assertIn("gst-registration", slugs)

    def test_service_detail_and_disabled_hidden(self):
        detail = self.client.get("/api/services/udyam-registration/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["official_portal_url"], "https://udyamregistration.gov.in/")
        self.assertGreater(len(detail.data["sources"]), 0)
        self.assertGreater(len(detail.data["document_requirements"]), 0)
        self.assertGreater(len(detail.data["step_by_step_guide"]), 0)

        # Disabled services must not be exposed publicly
        GovernmentService.objects.filter(slug="trade-license").update(
            availability_status="disabled"
        )
        hidden = self.client.get("/api/services/trade-license/")
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)

        missing = self.client.get("/api/services/does-not-exist/")
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)
