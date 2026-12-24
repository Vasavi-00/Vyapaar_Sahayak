from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from .services import create_notification


class NotificationsAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="notif@example.com",
            email="notif@example.com",
            password="StrongPassword#2026",
        )
        self.client.force_authenticate(user=self.user)

    def test_preferences_and_mark_read_flow(self):
        n1 = create_notification(self.user, "Doc reminder", "Check your checklist.", category="documents")
        create_notification(self.user, "App update", "Status changed.", category="application")

        listed = self.client.get("/api/notifications/")
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(listed.data["unread_count"], 2)

        mark_one = self.client.post(f"/api/notifications/{n1.id}/read/")
        self.assertEqual(mark_one.status_code, status.HTTP_200_OK)
        self.assertTrue(mark_one.data["is_read"])

        mark_all = self.client.post("/api/notifications/mark-all-read/")
        self.assertEqual(mark_all.status_code, status.HTTP_200_OK)
        self.assertEqual(mark_all.data["marked_read"], 1)

        # Disabling documents category stops new notifications of that type
        prefs = self.client.patch(
            "/api/notifications/preferences/",
            {"pending_doc_reminders": False},
            format="json",
        )
        self.assertEqual(prefs.status_code, status.HTTP_200_OK)
        self.assertFalse(prefs.data["pending_doc_reminders"])
        self.assertIsNone(
            create_notification(self.user, "Suppressed", "Should not save.", category="documents")
        )
