import re
import edge_tts

VOICES = {
    "fr": "fr-FR-DeniseNeural",
    "ar": "ar-MA-MounaNeural",  # voix marocaine : arabe et darija
}

ARABIC_CHARS = re.compile(r"[\u0600-\u06FF]")


def pick_voice(text: str) -> str:
    return VOICES["ar"] if ARABIC_CHARS.search(text) else VOICES["fr"]


async def synthesize(text: str) -> bytes:
    """Texte -> voix (MP3), gratuit, sans clé API."""
    communicate = edge_tts.Communicate(text, pick_voice(text))
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    if not audio:
        raise RuntimeError("edge-tts n'a renvoyé aucun audio")
    return bytes(audio)