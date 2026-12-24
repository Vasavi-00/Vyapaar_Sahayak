from unittest.mock import MagicMock, patch

import httpx2 as httpx
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from openai import AuthenticationError, BadRequestError, RateLimitError
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import BusinessProfile
from .models import Conversation, Message


def make_openai_error(cls, status_code, code, err_type=None, message="err"):
    request = httpx.Request("POST", "https://api.openai.com/v1/test")
    response = httpx.Response(
        status_code,
        json={"error": {"message": message, "type": err_type or code, "code": code}},
        request=request,
    )
    return cls(message=message, response=response, body=response.json())


class AssistantAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="owner@example.com",
            email="owner@example.com",
            password="StrongPassword#2026",
        )
        BusinessProfile.objects.create(
            user=self.user,
            business_name="Kiran Traders",
            business_type="trading",
            state="Maharashtra",
            district="Pune",
            preferred_language="en",
        )
        self.other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="StrongPassword#2026",
        )
        self.client.force_authenticate(user=self.user)
        self.chat_url = "/api/assistant/chat/"
        self.transcribe_url = "/api/assistant/transcribe/"
        self.conversations_url = "/api/assistant/conversations/"

    def test_chat_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            self.chat_url,
            {"message": "Hello", "language": "en"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_chat_validation_errors(self):
        empty = self.client.post(
            self.chat_url, {"message": "   ", "language": "en"}, format="json"
        )
        self.assertEqual(empty.status_code, status.HTTP_400_BAD_REQUEST)

        bad_lang = self.client.post(
            self.chat_url, {"message": "Hi", "language": "fr"}, format="json"
        )
        self.assertEqual(bad_lang.status_code, status.HTTP_400_BAD_REQUEST)

        bad_source = self.client.post(
            self.chat_url,
            {"message": "Hi", "language": "en", "source": "fax"},
            format="json",
        )
        self.assertEqual(bad_source.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("assistant.views.generate_ai_response")
    def test_chat_persists_conversation_and_multiturn_history(self, mock_gen):
        mock_gen.side_effect = [
            "You may need Udyam Registration.",
            "For Udyam, keep your PAN and business details ready.",
        ]

        first = self.client.post(
            self.chat_url,
            {
                "message": "I want to start a food business",
                "language": "en",
                "source": "voice",
            },
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data["answer"], "You may need Udyam Registration.")
        conv_id = first.data["conversation_id"]
        self.assertEqual(first.data["user_message"]["source"], "voice")
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(Message.objects.count(), 2)

        second = self.client.post(
            self.chat_url,
            {
                "message": "What documents do I need?",
                "language": "en",
                "source": "text",
                "conversation_id": conv_id,
            },
            format="json",
        )
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(second.data["conversation_id"], conv_id)
        self.assertEqual(Message.objects.filter(conversation_id=conv_id).count(), 4)

        _, second_kwargs = mock_gen.call_args_list[1]
        self.assertEqual(len(second_kwargs["history"]), 2)
        self.assertEqual(second_kwargs["history"][0]["role"], "user")
        self.assertEqual(second_kwargs["history"][1]["role"], "assistant")

    @patch("assistant.views.generate_ai_response")
    def test_chat_failure_does_not_persist_orphan_messages(self, mock_gen):
        mock_gen.side_effect = make_openai_error(
            RateLimitError, 429, "insufficient_quota", "insufficient_quota"
        )
        response = self.client.post(
            self.chat_url,
            {"message": "Hello", "language": "en"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(response.data["code"], "insufficient_quota")
        self.assertEqual(Conversation.objects.count(), 0)
        self.assertEqual(Message.objects.count(), 0)

    def test_conversation_crud_and_ownership_isolation(self):
        created = self.client.post(
            self.conversations_url,
            {"title": "Food License Plan", "language": "hi"},
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        conv_id = created.data["id"]

        listed = self.client.get(self.conversations_url)
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(listed.data["count"], 1)
        self.assertEqual(listed.data["results"][0]["title"], "Food License Plan")

        renamed = self.client.patch(
            f"{self.conversations_url}{conv_id}/",
            {"title": "FSSAI & GST Plan", "language": "te"},
            format="json",
        )
        self.assertEqual(renamed.status_code, status.HTTP_200_OK)
        self.assertEqual(renamed.data["title"], "FSSAI & GST Plan")
        self.assertEqual(renamed.data["language"], "te")

        # Another user cannot read, chat into, rename, or delete it
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(
            self.client.get(f"{self.conversations_url}{conv_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(f"{self.conversations_url}{conv_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                self.chat_url,
                {"message": "Sneaky", "language": "en", "conversation_id": conv_id},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Owner deletes successfully
        self.client.force_authenticate(user=self.user)
        deleted = self.client.delete(f"{self.conversations_url}{conv_id}/")
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Conversation.objects.count(), 0)

    @patch("assistant.views.generate_ai_response")
    def test_chat_distinguishes_rate_limit_exceeded(self, mock_gen):
        mock_gen.side_effect = make_openai_error(
            RateLimitError, 429, "rate_limit_exceeded", "requests"
        )
        response = self.client.post(
            self.chat_url,
            {"message": "Hello", "language": "en"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(response.data["code"], "rate_limit_exceeded")

    @patch("assistant.views.generate_ai_response")
    def test_chat_handles_auth_error(self, mock_gen):
        mock_gen.side_effect = make_openai_error(
            AuthenticationError, 401, "invalid_api_key", "invalid_request_error"
        )
        response = self.client.post(
            self.chat_url,
            {"message": "Hello", "language": "en"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["code"], "authentication_error")

    def test_transcribe_validation_errors(self):
        missing = self.client.post(
            self.transcribe_url, {"language": "en"}, format="multipart"
        )
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)

        empty_audio = SimpleUploadedFile("empty.webm", b"", content_type="audio/webm")
        empty_resp = self.client.post(
            self.transcribe_url,
            {"audio": empty_audio, "language": "en"},
            format="multipart",
        )
        self.assertEqual(empty_resp.status_code, status.HTTP_400_BAD_REQUEST)

        bad_ext = SimpleUploadedFile("note.txt", b"hello", content_type="text/plain")
        bad_resp = self.client.post(
            self.transcribe_url,
            {"audio": bad_ext, "language": "en"},
            format="multipart",
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

    @patch(
        "assistant.views.transcribe_audio_file",
        return_value="I want to register a bakery",
    )
    def test_transcribe_success(self, mock_transcribe):
        audio = SimpleUploadedFile(
            "voice.webm", b"\x1a\x45\xdf\xa3data", content_type="audio/webm"
        )
        response = self.client.post(
            self.transcribe_url,
            {"audio": audio, "language": "en"},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["text"], "I want to register a bakery")
        mock_transcribe.assert_called_once()

    @patch("assistant.views.transcribe_audio_file")
    def test_transcribe_handles_bad_request(self, mock_transcribe):
        mock_transcribe.side_effect = make_openai_error(
            BadRequestError, 400, "invalid_file", "invalid_request_error"
        )
        audio = SimpleUploadedFile("voice.ogg", b"corrupt", content_type="audio/ogg")
        response = self.client.post(
            self.transcribe_url,
            {"audio": audio, "language": "te"},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["code"], "invalid_file")

    @patch("assistant.services.get_openai_client")
    def test_service_uses_responses_multiturn_and_transcribe_sdks(
        self, mock_client_factory
    ):
        mock_client = MagicMock()
        mock_client.responses.create.return_value = MagicMock(output_text="Guidance text")
        mock_client.audio.transcriptions.create.return_value = MagicMock(text="Namaste")
        mock_client_factory.return_value = mock_client

        from assistant.services import generate_ai_response, transcribe_audio_file

        ans = generate_ai_response(
            "Next step?",
            "hi",
            "Business: Demo",
            history=[
                {"role": "user", "content": "Hi"},
                {"role": "assistant", "content": "Hello"},
            ],
        )
        self.assertEqual(ans, "Guidance text")
        _, resp_kwargs = mock_client.responses.create.call_args
        self.assertIsInstance(resp_kwargs["input"], list)
        self.assertEqual(len(resp_kwargs["input"]), 3)

        audio = SimpleUploadedFile("clip.ogg", b"ogg-bytes", content_type="audio/ogg")
        txt = transcribe_audio_file(audio, "hi")
        self.assertEqual(txt, "Namaste")
        _, trans_kwargs = mock_client.audio.transcriptions.create.call_args
        self.assertEqual(trans_kwargs["languages"], ["hi"])

    @patch("assistant.views.generate_ai_response", return_value="Please keep sensitive data private.")
    def test_sensitive_data_warning_and_redaction(self, _mock_gen):
        resp = self.client.post(
            self.chat_url,
            {"message": "My Aadhaar is 1234 5678 9012", "language": "en"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("safety_warning", resp.data)
        saved = Message.objects.filter(role="user").first()
        self.assertNotIn("1234 5678 9012", saved.content)

    def test_build_business_context_includes_missing_info(self):
        from assistant.services import build_business_context

        ctx = build_business_context(self.user)
        self.assertIn("Kiran Traders", ctx)
        self.assertIn("Missing profile information:", ctx)
        self.assertIn("Preliminary services to consider:", ctx)
