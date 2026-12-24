from django.shortcuts import render

# Create your views here.

import logging

from openai import (
    APIConnectionError,
    APIStatusError,
    RateLimitError,
)

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from rest_framework.parsers import MultiPartParser, FormParser
from .services import generate_ai_response, transcribe_audio_file
from openai import APIConnectionError, APIStatusError, RateLimitError


logger = logging.getLogger(__name__)


class ChatView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        message = request.data.get("message", "")
        language = request.data.get("language", "en")

        # Validate message
        if not isinstance(message, str) or not message.strip():
            return Response(
                {"error": "Please enter a message."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(message) > 4000:
            return Response(
                {"error": "Message cannot exceed 4000 characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate language
        if language not in ["en", "hi", "te"]:
            return Response(
                {"error": "Unsupported language."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get basic business profile
        business_context = "Business profile not available."

        try:
            profile = request.user.business_profile

            business_context = (
                f"Business name: {profile.business_name}\n"
                f"Business type: {profile.business_type}\n"
                f"State: {profile.state}\n"
                f"District: {profile.district}"
            )

        except Exception:
            pass

        try:

            answer = generate_ai_response(
                message=message.strip(),
                language=language,
                business_context=business_context,
            )

            if not answer:
                return Response(
                    {"error": "AI returned an empty response."},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

            return Response(
                {
                    "message": message,
                    "answer": answer,
                    "language": language,
                },
                status=status.HTTP_200_OK,
            )

        except ValueError as error:
            logger.error("AI configuration error: %s", error)

            return Response(
                {"error": "AI service is not configured correctly."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        except RateLimitError:
            return Response(
                {"error": "AI usage limit reached. Please try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        except APIConnectionError:
            logger.exception("OpenAI connection error.")

            return Response(
                {"error": "Unable to connect to the AI service."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        except APIStatusError:
            logger.exception("OpenAI API error.")

            return Response(
                {"error": "The AI service returned an error."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        except Exception:
            logger.exception("Unexpected AI assistant error.")

            return Response(
                {"error": "Something went wrong. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

class TranscribeAudioView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        audio_file = request.FILES.get("audio")
        language = request.data.get("language", "en")

        if not audio_file:
            return Response(
                {"error": "No audio recording was received."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if language not in ["en", "hi", "te"]:
            return Response(
                {"error": "Unsupported language."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if audio_file.size == 0:
            return Response(
                {"error": "The audio recording is empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if audio_file.size > 25 * 1024 * 1024:
            return Response(
                {"error": "Audio must be smaller than 25 MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        allowed_extensions = [
            ".webm", ".wav", ".mp3", ".m4a",
            ".mp4", ".mpeg", ".mpga", ".ogg", ".flac"
        ]

        filename = audio_file.name.lower()

        if not any(filename.endswith(ext) for ext in allowed_extensions):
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

        except ValueError:
            return Response(
                {"error": "OpenAI API key is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        except RateLimitError as error:
            logger.error(
                "OpenAI 429 error | code=%s | type=%s | message=%s",
                getattr(error, "code", None),
                getattr(error, "type", None),
                str(error),
            )

            return Response(
                {
                    "error": "OpenAI API usage or rate limit reached.",
                    "code": getattr(error, "code", None),
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        except APIConnectionError:
            return Response(
                {"error": "Could not connect to OpenAI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        except APIStatusError:
            logger.exception("OpenAI transcription API error.")
            return Response(
                {"error": "OpenAI could not transcribe this recording."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        except Exception:
            logger.exception("Unexpected transcription error.")
            return Response(
                {"error": "Something went wrong during transcription."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
