import os
import re

from django.conf import settings
from openai import OpenAI

SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
}

ALLOWED_AUDIO_EXTENSIONS = {
    ".webm",
    ".wav",
    ".mp3",
    ".m4a",
    ".mp4",
    ".mpeg",
    ".mpga",
    ".ogg",
    ".flac",
}

MAX_HISTORY_MESSAGES = 12

# Lightweight patterns to gently warn users against sharing sensitive IDs/OTPs in chat
AADHAAR_SPACED_RE = re.compile(r"\b\d{4}[\s-]\d{4}[\s-]\d{4}\b")
AADHAAR_KEYWORD_RE = re.compile(r"\b(?:aadhaar|aadhar)\b.{0,20}\b\d{10,12}\b", re.IGNORECASE)
OTP_KEYWORD_RE = re.compile(r"\b(?:otp|one[\s-]?time[\s-]?password)\b.{0,15}\b\d{4,8}\b", re.IGNORECASE)


def detect_sensitive_data(text):
    """Return a gentle warning message if text appears to contain Aadhaar/OTP data."""
    if not text:
        return None
    if (
        AADHAAR_SPACED_RE.search(text)
        or AADHAAR_KEYWORD_RE.search(text)
        or OTP_KEYWORD_RE.search(text)
    ):
        return (
            "Please do not share Aadhaar numbers, OTPs, passwords, or bank credentials "
            "in chat. Enter sensitive details only on official government portals."
        )
    return None


def get_openai_client():
    """Return a configured OpenAI client or raise ValueError if missing key."""
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not configured.")

    return OpenAI(
        api_key=settings.OPENAI_API_KEY,
        timeout=getattr(settings, "OPENAI_TIMEOUT_SECONDS", 45.0),
        max_retries=1,
    )


def make_conversation_title(text, max_length=60):
    """Build a short single-line title from the user's opening message."""
    cleaned = " ".join((text or "").strip().split())
    if not cleaned:
        return "New Conversation"
    if len(cleaned) <= max_length:
        return cleaned
    return f"{cleaned[: max_length - 3].rstrip()}..."


def build_business_context(user):
    """Build a rich, non-sensitive summary of the user's business profile for the AI."""
    try:
        profile = user.business_profile
    except Exception:
        return "Business profile not available."

    lines = [
        f"Business name: {profile.business_name}",
        f"Business type: {profile.get_business_type_display()}",
        f"State: {profile.state}",
        f"District: {profile.district}",
        f"Preferred language: {profile.get_preferred_language_display()}",
    ]

    if profile.business_activity:
        lines.append(f"Business activity: {profile.business_activity}")
    if profile.sector_classification:
        lines.append(f"Sector classification: {profile.get_sector_classification_display()}")
    if profile.establishment_status:
        lines.append(f"Establishment status: {profile.get_establishment_status_display()}")
    if profile.approximate_investment is not None:
        lines.append(f"Approximate investment (INR): {profile.approximate_investment}")
    if profile.employee_count is not None:
        lines.append(f"Employee count: {profile.employee_count}")
    if profile.annual_turnover_range:
        lines.append(f"Annual turnover range: {profile.get_annual_turnover_range_display()}")
    if profile.establishment_date is not None:
        lines.append(f"Establishment date: {profile.establishment_date.isoformat()}")
    if profile.interstate_supply is not None:
        lines.append(f"Makes interstate supplies: {'Yes' if profile.interstate_supply else 'No'}")
    if profile.online_selling is not None:
        lines.append(f"Sells online / e-commerce: {'Yes' if profile.online_selling else 'No'}")
    if profile.food_business_subtype:
        lines.append(f"Food business category: {profile.get_food_business_subtype_display()}")

    completion = profile.get_completion_summary()
    lines.append(f"Profile completion: {completion['completion_percentage']}%")

    missing_labels = [item["label"] for item in completion["missing_fields"]]
    if missing_labels:
        lines.append("Missing profile information: " + ", ".join(missing_labels))

    recs = profile.get_recommended_services()
    if recs:
        rec_summary = ", ".join(f"{r['name']} ({r['relevance']})" for r in recs)
        lines.append(f"Preliminary services to consider: {rec_summary}")

    return "\n".join(lines)


def extract_openai_error_info(error):
    """Safely extract structured code/type from an OpenAI SDK exception."""
    code = getattr(error, "code", None)
    err_type = getattr(error, "type", None)
    status_code = getattr(error, "status_code", None)

    body = getattr(error, "body", None)
    if isinstance(body, dict):
        nested = body.get("error")
        if isinstance(nested, dict):
            code = code or nested.get("code")
            err_type = err_type or nested.get("type")
        else:
            code = code or body.get("code")
            err_type = err_type or body.get("type")

    return {
        "code": code,
        "type": err_type,
        "status_code": status_code,
    }


def generate_ai_response(message, language, business_context, history=None):
    """Send a user's message (with optional multi-turn history) to OpenAI Responses API."""
    selected_language = SUPPORTED_LANGUAGES.get(language, "English")

    instructions = f"""
You are Vyapaar Sahayak, an AI business guidance assistant
for small businesses and MSMEs in India.

Your role:
1. Help business owners understand government registrations (Udyam, GST, FSSAI, Shops & Establishments, and related compliance).
2. Explain processes and terminology in simple, practical language.
3. Use the business profile below — do NOT re-ask facts that are already filled in.
4. Ask 1 or 2 relevant follow-up questions only when key information is missing for giving accurate next steps.
5. Provide clear, step-by-step guidance and distinguish mandatory vs conditional requirements.
6. Respond strictly in {selected_language}.
7. Be polite, patient, and practical.

Business profile:
{business_context}

Accuracy and safety:
- Never invent government rules, fees, eligibility criteria, or deadlines.
- Clearly identify information that needs official verification.
- Do not claim that an application has been submitted.
- Never ask for Aadhaar numbers, OTPs, passwords, or bank credentials.
- Do not request sensitive identity documents in this conversation.
- Distinguish general guidance from confirmed regulatory requirements.
- Keep responses concise and easy to listen to when read aloud.
"""

    if history:
        trimmed = list(history)[-MAX_HISTORY_MESSAGES:]
        input_payload = [
            {"role": item["role"], "content": item["content"]}
            for item in trimmed
            if item.get("role") in {"user", "assistant"} and item.get("content")
        ]
        input_payload.append({"role": "user", "content": message})
    else:
        input_payload = message

    client = get_openai_client()

    response = client.responses.create(
        model=getattr(settings, "OPENAI_MODEL", "gpt-6-luna"),
        instructions=instructions,
        input=input_payload,
    )

    return (response.output_text or "").strip()


def transcribe_audio_file(audio_file, language="en"):
    """Transcribe an uploaded audio file using OpenAI audio transcription."""
    selected_language = language if language in SUPPORTED_LANGUAGES else "en"
    client = get_openai_client()

    safe_name = os.path.basename(audio_file.name or "recording.webm")
    audio_bytes = audio_file.read()

    transcription = client.audio.transcriptions.create(
        model=getattr(settings, "OPENAI_TRANSCRIBE_MODEL", "gpt-transcribe"),
        file=(
            safe_name,
            audio_bytes,
            audio_file.content_type or "application/octet-stream",
        ),
        languages=[selected_language],
    )

    return (transcription.text or "").strip()
