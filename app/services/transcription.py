"""Audio transcription via the OpenAI Whisper API.

This is the ingestion path for uploaded audio files. (Live-meeting capture —
the Fireflies "bot joins your call" feature — would plug in here, feeding
recorded audio to the same transcribe() function.)
"""

from openai import OpenAI

from app.config import settings


def transcribe(audio_path: str) -> str:
    """Transcribe an audio file to plain text. Returns the transcript string."""
    if not settings.openai_api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set — required to transcribe audio uploads."
        )

    client = OpenAI(api_key=settings.openai_api_key)
    with open(audio_path, "rb") as f:
        result = client.audio.transcriptions.create(
            model=settings.whisper_model,
            file=f,
        )
    return result.text
