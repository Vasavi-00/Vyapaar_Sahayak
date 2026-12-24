from unittest.mock import patch

from django.test import TestCase


class HealthCheckTests(TestCase):
    def test_health_check_ok(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["database"], "ok")
        self.assertEqual(data["application"], "Vyapaar Sahayak")

    @patch("core.views.connection.cursor", side_effect=RuntimeError("db down"))
    def test_health_check_db_unavailable(self, _mock_cursor):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data["status"], "degraded")
        self.assertEqual(data["database"], "unavailable")
        self.assertNotIn("db down", str(data))
