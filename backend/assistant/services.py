
from django.conf import settings
from openai import OpenAI


def generate_ai_response(message, language, business_context):
    """
    Sends a user's message to OpenAI and returns the AI response.
    """

    if not settings.OPENAI_API_KEY:
        raise ValueError("OpenAI API key is not configured.")

    language_names = {
        "en": "English",
        "hi": "Hindi",
        "te": "Telugu",
    }

    selected_language = language_names.get(language, "English")

    instructions = f"""
You are Vyapaar Sahayak, an AI business guidance assistant
for small businesses and MSMEs in India.

Your role:
1. Help business owners understand government registrations.
2. Explain processes in simple language.
3. Ask relevant questions when information is missing.
4. Provide clear, step-by-step guidance.
5. Respond in {selected_language}.
6. Be polite, patient and practical.

Business profile:
{business_context}

Accuracy and safety:
- Never invent government rules, fees or deadlines.
- Clearly identify information that needs official verification.
- Do not claim that an application has been submitted.
- Never ask for Aadhaar numbers, OTPs, passwords or bank credentials.
- Do not request sensitive identity documents in this conversation.
- Distinguish general guidance from confirmed regulatory requirements.
- Keep responses concise and understandable.
"""

    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    response = client.responses.create(
        model=settings.OPENAI_MODEL,
        instructions=instructions,
        input=message,
    )

    return response.output_text

def transcribe_audio_file(audio_file, language="en"):
    from django.conf import settings
    from openai import OpenAI

    if not settings.OPENAI_API_KEY:
        raise ValueError("OpenAI API key is not configured.")

    language_codes = {
        "en": "en",
        "hi": "hi",
        "te": "te",
    }

    selected_language = language_codes.get(language, "en")

    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    audio_bytes = audio_file.read()

    transcription = client.audio.transcriptions.create(
        model="gpt-transcribe",
        file=(
            audio_file.name,
            audio_bytes,
            audio_file.content_type or "application/octet-stream",
        ),
        languages=[selected_language],
    )

    return transcription.text
