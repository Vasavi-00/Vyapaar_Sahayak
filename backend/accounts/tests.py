from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from .models import BusinessProfile


class AccountsAPITests(APITestCase):
    def setUp(self):
        self.register_url = "/api/accounts/register/"
        self.login_url = "/api/accounts/login/"
        self.refresh_url = "/api/accounts/token/refresh/"
        self.profile_url = "/api/accounts/profile/"
        self.insights_url = "/api/accounts/insights/"
        self.valid_payload = {
            "first_name": "Asha",
            "last_name": "Rao",
            "email": "asha@example.com",
            "password": "StrongPassword#2026",
            "business_name": "Asha Foods",
            "business_type": "food",
            "state": "Telangana",
            "district": "Hyderabad",
            "preferred_language": "te",
        }

    def test_register_login_refresh_and_profile_flow(self):
        reg = self.client.post(self.register_url, self.valid_payload, format="json")
        self.assertEqual(reg.status_code, status.HTTP_201_CREATED)
        self.assertEqual(reg.data["user"]["email"], "asha@example.com")
        self.assertEqual(reg.data["business"]["business_name"], "Asha Foods")

        dup_payload = {**self.valid_payload, "email": "ASHA@example.com"}
        dup = self.client.post(self.register_url, dup_payload, format="json")
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        login = self.client.post(
            self.login_url,
            {"username": "asha@example.com", "password": "StrongPassword#2026"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertIn("access", login.data)
        self.assertIn("refresh", login.data)

        refreshed = self.client.post(
            self.refresh_url,
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(refreshed.status_code, status.HTTP_200_OK)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refreshed.data['access']}")
        get_profile = self.client.get(self.profile_url)
        self.assertEqual(get_profile.status_code, status.HTTP_200_OK)
        self.assertEqual(get_profile.data["user"]["email"], "asha@example.com")
        self.assertLess(get_profile.data["completion_percentage"], 100)
        self.assertIsNotNone(get_profile.data["next_question"])

        # Food business should include FSSAI in preliminary recommendations
        rec_slugs = [r["slug"] for r in get_profile.data["recommendations"]]
        self.assertIn("fssai-registration", rec_slugs)
        self.assertIn("udyam-registration", rec_slugs)
        self.assertIn("gst-registration", rec_slugs)

        patch_profile = self.client.patch(
            self.profile_url,
            {
                "business_activity": "Bakery and catering",
                "sector_classification": "manufacturing",
                "establishment_status": "existing",
                "approximate_investment": "500000.00",
                "employee_count": 6,
                "annual_turnover_range": "20l_to_40l",
                "establishment_date": "2024-06-15",
                "food_business_subtype": "catering",
                "interstate_supply": True,
                "role": "admin",  # Read-only: must NOT escalate privileges!
            },
            format="json",
        )
        self.assertEqual(patch_profile.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_profile.data["completion_percentage"], 100)
        self.assertEqual(patch_profile.data["role"], "business_owner")

        insights = self.client.get(self.insights_url)
        self.assertEqual(insights.status_code, status.HTTP_200_OK)
        self.assertEqual(insights.data["completion_percentage"], 100)
        self.assertIsNone(insights.data["next_question"])

    def test_negative_investment_rejected(self):
        self.client.post(self.register_url, self.valid_payload, format="json")
        user = User.objects.get(username="asha@example.com")
        self.client.force_authenticate(user=user)

        resp = self.client.patch(
            self.profile_url,
            {"approximate_investment": "-100"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_password_rejected(self):
        payload = {**self.valid_payload, "password": "password"}
        response = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)

    def test_invalid_login_rejected(self):
        self.client.post(self.register_url, self.valid_payload, format="json")
        response = self.client.post(
            self.login_url,
            {"username": "asha@example.com", "password": "WrongPassword123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_protected_profile_requires_auth(self):
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_business_profile_returns_404(self):
        user = User.objects.create_user(
            username="orphan@example.com",
            email="orphan@example.com",
            password="StrongPassword#2026",
        )
        self.client.force_authenticate(user=user)
        self.assertFalse(BusinessProfile.objects.filter(user=user).exists())

        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
