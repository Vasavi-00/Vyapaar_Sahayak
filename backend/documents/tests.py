import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import BusinessProfile


class DocumentsAPITests(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp(prefix="vs_docs_test_")
        call_command("seed_services", verbosity=0)

        self.user = User.objects.create_user(
            username="docs@example.com",
            email="docs@example.com",
            password="StrongPassword#2026",
        )
        BusinessProfile.objects.create(
            user=self.user,
            business_name="Neha Bakery",
            business_type="food",
            state="Karnataka",
            district="Bengaluru",
            preferred_language="en",
        )
        self.other_user = User.objects.create_user(
            username="other_docs@example.com",
            email="other_docs@example.com",
            password="StrongPassword#2026",
        )
        self.client.force_authenticate(user=self.user)

    def tearDown(self):
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_generate_checklist_toggle_and_pdf_export(self):
        gen = self.client.post(
            "/api/documents/checklists/generate/",
            {"service_slug": "gst-registration"},
            format="json",
        )
        self.assertEqual(gen.status_code, status.HTTP_201_CREATED)
        checklist_id = gen.data["id"]
        self.assertGreater(gen.data["summary"]["total_count"], 0)

        # Mark first item completed
        first_item_id = gen.data["items"][0]["id"]
        patch = self.client.patch(
            f"/api/documents/items/{first_item_id}/",
            {"is_completed": True, "notes": "Ready in folder"},
            format="json",
        )
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        self.assertTrue(patch.data["is_completed"])

        # Re-generating keeps completed status
        regen = self.client.post(
            "/api/documents/checklists/generate/",
            {"service_slug": "gst-registration"},
            format="json",
        )
        self.assertEqual(regen.status_code, status.HTTP_200_OK)
        self.assertEqual(regen.data["summary"]["completed_count"], 1)

        # PDF export returns valid PDF header
        pdf_resp = self.client.get(f"/api/documents/checklists/{checklist_id}/pdf/")
        self.assertEqual(pdf_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_resp["Content-Type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF-1.4"))
        self.assertEqual(pdf_resp["X-Content-Type-Options"], "nosniff")

        # Cross-user access blocked
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(
            self.client.get(f"/api/documents/checklists/{checklist_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.get(f"/api/documents/checklists/{checklist_id}/pdf/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_upload_validation_and_secure_download(self):
        with override_settings(MEDIA_ROOT=self.media_dir):
            gen = self.client.post(
                "/api/documents/checklists/generate/",
                {"service_slug": "gst-registration"},
                format="json",
            )
            items = gen.data["items"]
            sensitive_item = next(i for i in items if i["is_sensitive"])
            normal_item = next(i for i in items if not i["is_sensitive"])

            # Sensitive doc upload must be rejected
            sens_resp = self.client.post(
                f"/api/documents/items/{sensitive_item['id']}/upload/",
                {"file": SimpleUploadedFile("pan.pdf", b"%PDF-1.4", content_type="application/pdf")},
                format="multipart",
            )
            self.assertEqual(sens_resp.status_code, status.HTTP_400_BAD_REQUEST)

            # Disallowed extension rejected
            bad_ext = self.client.post(
                f"/api/documents/items/{normal_item['id']}/upload/",
                {"file": SimpleUploadedFile("script.exe", b"MZ", content_type="application/octet-stream")},
                format="multipart",
            )
            self.assertEqual(bad_ext.status_code, status.HTTP_400_BAD_REQUEST)

            # Valid PDF upload succeeds
            upload = self.client.post(
                f"/api/documents/items/{normal_item['id']}/upload/",
                {"file": SimpleUploadedFile("rent_agreement.pdf", b"%PDF-1.4 fake-pdf", content_type="application/pdf")},
                format="multipart",
            )
            self.assertEqual(upload.status_code, status.HTTP_200_OK)
            self.assertTrue(upload.data["has_file"])
            self.assertTrue(upload.data["is_completed"])

            # Owner download succeeds with nosniff + attachment
            dl = self.client.get(f"/api/documents/items/{normal_item['id']}/download/")
            self.assertEqual(dl.status_code, status.HTTP_200_OK)
            self.assertEqual(dl["X-Content-Type-Options"], "nosniff")
            self.assertIn("attachment", dl["Content-Disposition"])
            dl.close()  # Release file handle on Windows before deleting

            # Other user cannot download
            self.client.force_authenticate(user=self.other_user)
            self.assertEqual(
                self.client.get(f"/api/documents/items/{normal_item['id']}/download/").status_code,
                status.HTTP_404_NOT_FOUND,
            )

            # Owner removes file cleanly
            self.client.force_authenticate(user=self.user)
            removed = self.client.delete(
                f"/api/documents/items/{normal_item['id']}/upload/"
            )
            self.assertEqual(removed.status_code, status.HTTP_200_OK)
            self.assertFalse(removed.data["has_file"])
