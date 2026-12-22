from openai import OpenAI
from app.core.config import get_settings

_settings = get_settings()

# Groq expose une API compatible OpenAI
_client = OpenAI(
    api_key=_settings.groq_api_key,
    base_url="https://api.groq.com/openai/v1",
)


def transcribe(
    audio_bytes: bytes,
    filename: str = "voice.webm",
    language: str | None = None,
) -> tuple[str, str | None]:
    """Voix -> texte avec Whisper (Groq). Retourne (texte, langue détectée).

    language : code ISO optionnel ("fr", "ar"). Si None, Whisper détecte seul.
    """
    kwargs = {}
    if language:
        kwargs["language"] = language

    result = _client.audio.transcriptions.create(
        model=_settings.stt_model,
        file=(filename, audio_bytes),
        response_format="verbose_json",
        temperature=0.0,
        **kwargs,
    )
    text = (result.text or "").strip()
    detected = getattr(result, "language", None)  # ex. "french", "arabic"
    return text, detected