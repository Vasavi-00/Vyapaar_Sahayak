import logging
import os

from django.db import transaction
from django.db.models import Count
from django.utils import timezone
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
)
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import Conversation, Message
from .serializers import (
    ConversationDetailSerializer,
    ConversationListSerializer,
    MessageSerializer,
)
from .services import (
    ALLOWED_AUDIO_EXTENSIONS,
    MAX_HISTORY_MESSAGES,
    SUPPORTED_LANGUAGES,
    build_business_context,
    detect_sensitive_data,
    extract_openai_error_info,
    generate_ai_response,
    make_conversation_title,
    transcribe_audio_file,
)

logger = logging.getLogger(__name__)

MAX_AUDIO_BYTES = 25 * 1024 * 1024
MAX_MESSAGE_LENGTH = 4000


def handle_openai_exception(error, operation_name):
    """Map OpenAI SDK exceptions to safe, diagnostic HTTP responses."""
    if isinstance(error, ValueError):
        logger.error("OpenAI configuration error during %s: %s", operation_name, error)
        return Response(
            {
                "error": "AI service is not configured correctly. Please contact the administrator.",
                "code": "configuration_error",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if isinstance(error, AuthenticationError):
        info = extract_openai_error_info(error)
        logger.error(
            "OpenAI auth error during %s | status=%s | code=%s | type=%s",
            operation_name,
            info["status_code"],
            info["code"],
            info["type"],
        )
        return Response(
            {
                "error": "AI service authentication failed. Please verify the OpenAI API key.",
                "code": "authentication_error",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if isinstance(error, RateLimitError):
        info = extract_openai_error_info(error)
        logger.error(
            "OpenAI 429 during %s | status=%s | code=%s | type=%s | message=%s",
            operation_name,
            info["status_code"],
            info["code"],
            info["type"],
            str(error),
        )

        is_quota = (
            info["code"] == "insufficient_quota"
            or info["type"] == "insufficient_quota"
        )
        if is_quota:
            return Response(
                {
                    "error": (
                        "OpenAI API quota exhausted (billing/credits required). "
                        "Please check your API billing balance on platform.openai.com."
                    ),
                    "code": "insufficient_quota",
                    "type": info["type"] or "insufficient_quota",
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        return Response(
            {
                "error": "OpenAI rate limit reached. Please wait a moment and try again.",
                "code": info["code"] or "rate_limit_exceeded",
                "type": info["type"],
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    if isinstance(error, BadRequestError):
        info = extract_openai_error_info(error)
        logger.warning(
            "OpenAI bad request during %s | status=%s | code=%s | type=%s | message=%s",
            operation_name,
            info["status_code"],
            info["code"],
            info["type"],
            str(error),
        )
        message = (
            "The audio format or recording could not be processed. Please try again."
            if operation_name == "transcription"
            else "The AI request could not be processed. Please rephrase and try again."
        )
        return Response(
            {
                "error": message,
                "code": info["code"] or "bad_request",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(error, APITimeoutError):
        logger.warning("OpenAI timeout during %s.", operation_name)
        return Response(
            {
                "error": "The AI service timed out. Please try again.",
                "code": "timeout",
            },
            status=status.HTTP_504_GATEWAY_TIMEOUT,
        )

    if isinstance(error, APIConnectionError):
        logger.exception("OpenAI connection error during %s.", operation_name)
        return Response(
            {
                "error": "Unable to connect to the AI service. Please try again later.",
                "code": "connection_error",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if isinstance(error, APIStatusError):
        info = extract_openai_error_info(error)
        logger.exception(
            "OpenAI API error during %s | status=%s | code=%s | type=%s",
            operation_name,
            info["status_code"],
            info["code"],
            info["type"],
        )
        message = (
            "OpenAI could not transcribe this recording."
            if operation_name == "transcription"
            else "The AI service returned an error. Please try again."
        )
        return Response(
            {
                "error": message,
                "code": info["code"] or "api_status_error",
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    logger.exception("Unexpected error during %s.", operation_name)
    return Response(
        {
            "error": (
                "Something went wrong during transcription."
                if operation_name == "transcription"
                else "Something went wrong. Please try again."
            ),
            "code": "internal_error",
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


class ConversationListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ConversationListSerializer

    def get_queryset(self):
        return (
            Conversation.objects.filter(user=self.request.user)
            .annotate(message_count=Count("messages"))
            .order_by("-updated_at", "-id")
        )

    def perform_create(self, serializer):
        language = self.request.data.get("language", "en")
        if language not in SUPPORTED_LANGUAGES:
            language = "en"
        title = (self.request.data.get("title") or "New Conversation").strip()[:200]
        serializer.save(user=self.request.user, language=language, title=title or "New Conversation")


class ConversationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_conversation(self, user, pk):
        try:
            return Conversation.objects.prefetch_related("messages").get(
                pk=pk,
                user=user,
            )
        except Conversation.DoesNotExist:
            return None

    def get(self, request, pk):
        conversation = self._get_conversation(request.user, pk)
        if conversation is None:
            return Response(
                {"error": "Conversation not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(ConversationDetailSerializer(conversation).data)

    def patch(self, request, pk):
        conversation = self._get_conversation(request.user, pk)
        if conversation is None:
            return Response(
                {"error": "Conversation not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        updated_fields = ["updated_at"]
        if "title" in request.data:
            new_title = str(request.data.get("title", "")).strip()
            if not new_title:
                return Response(
                    {"error": "Title cannot be empty."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            conversation.title = new_title[:200]
            updated_fields.append("title")

        if "language" in request.data:
            new_lang = request.data.get("language")
            if new_lang not in SUPPORTED_LANGUAGES:
                return Response(
                    {"error": "Unsupported language."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            conversation.language = new_lang
            updated_fields.append("language")

        conversation.save(update_fields=updated_fields)
        return Response(ConversationDetailSerializer(conversation).data)

    def delete(self, request, pk):
        conversation = self._get_conversation(request.user, pk)
        if conversation is None:
            return Response(
                {"error": "Conversation not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        conversation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChatView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "assistant"

    def post(self, request):
        message = request.data.get("message", "")
        language = request.data.get("language", "en")
        source = request.data.get("source", "text")
        conversation_id = request.data.get("conversation_id")

        if not isinstance(message, str) or not message.strip():
            return Response(
                {"error": "Please enter a message."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cleaned_message = message.strip()
        if len(cleaned_message) > MAX_MESSAGE_LENGTH:
            return Response(
                {"error": f"Message cannot exceed {MAX_MESSAGE_LENGTH} characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if language not in SUPPORTED_LANGUAGES:
            return Response(
                {"error": "Unsupported language."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if source not in {"text", "voice"}:
            return Response(
                {"error": "Invalid message source."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing_conversation = None
        history = []

        if conversation_id is not None and conversation_id != "":
            try:
                existing_conversation = Conversation.objects.get(
                    pk=conversation_id,
                    user=request.user,
                )
            except (Conversation.DoesNotExist, ValueError, TypeError):
                return Response(
                    {"error": "Conversation not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            recent_messages = list(
                existing_conversation.messages.order_by("-created_at", "-id")[
                    :MAX_HISTORY_MESSAGES
                ]
            )
            recent_messages.reverse()
            history = [
                {"role": m.role, "content": m.content}
                for m in recent_messages
            ]

        business_context = build_business_context(request.user)
        safety_warning = detect_sensitive_data(cleaned_message)

        try:
            answer = generate_ai_response(
                message=cleaned_message,
                language=language,
                business_context=business_context,
                history=history,
            )

            if not answer:
                return Response(
                    {"error": "AI returned an empty response.", "code": "empty_response"},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

            # Avoid storing raw Aadhaar/OTP digits if user accidentally pasted them
            stored_user_text = (
                "[Sensitive information redacted — do not share Aadhaar/OTP in chat]"
                if safety_warning
                else cleaned_message
            )

            with transaction.atomic():
                if existing_conversation is None:
                    conversation = Conversation.objects.create(
                        user=request.user,
                        title=make_conversation_title(stored_user_text),
                        language=language,
                    )
                else:
                    conversation = existing_conversation
                    if conversation.title == "New Conversation":
                        conversation.title = make_conversation_title(stored_user_text)
                    conversation.language = language
                    conversation.updated_at = timezone.now()
                    conversation.save(update_fields=["title", "language", "updated_at"])

                user_msg = Message.objects.create(
                    conversation=conversation,
                    role="user",
                    content=stored_user_text,
                    source=source,
                    language=language,
                )
                assistant_msg = Message.objects.create(
                    conversation=conversation,
                    role="assistant",
                    content=answer,
                    source=source,
                    language=language,
                )

            response_payload = {
                "conversation_id": conversation.id,
                "conversation_title": conversation.title,
                "message": stored_user_text,
                "answer": answer,
                "language": language,
                "user_message": MessageSerializer(user_msg).data,
                "assistant_message": MessageSerializer(assistant_msg).data,
            }
            if safety_warning:
                response_payload["safety_warning"] = safety_warning

            return Response(response_payload, status=status.HTTP_200_OK)
        except Exception as error:
            return handle_openai_exception(error, "chat")


class TranscribeAudioView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "assistant"

    def post(self, request):
        audio_file = request.FILES.get("audio")
        language = request.data.get("language", "en")

        if not audio_file:
            return Response(
                {"error": "No audio recording was received."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if language not in SUPPORTED_LANGUAGES:
            return Response(
                {"error": "Unsupported language."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if audio_file.size == 0:
            return Response(
                {"error": "The audio recording is empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if audio_file.size > MAX_AUDIO_BYTES:
            return Response(
                {"error": "Audio must be smaller than 25 MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ext = os.path.splitext(audio_file.name or "")[1].lower()
        if ext not in ALLOWED_AUDIO_EXTENSIONS:
            return Response(
                {"error": "Unsupported audio file format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            transcript = transcribe_audio_file(
                audio_file=audio_file,
                language=language,
            )

            return Response(
                {
                    "text": transcript,
                    "language": language,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as error:
            return handle_openai_exception(error, "transcription")
