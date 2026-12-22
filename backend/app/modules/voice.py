from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.integrations import edge_tts_service, groq_stt

router = APIRouter(prefix="/api/voice", tags=["voice"])


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


@router.post("/stt")
def speech_to_text(
    audio: UploadFile = File(...),
    language: str | None = Query(default=None, description="fr, ar... (auto si vide)"),
):
    data = audio.file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Fichier audio vide")
    try:
        text, detected = groq_stt.transcribe(
            data, filename=audio.filename or "voice.webm", language=language
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
    return {"text": text, "language": detected}


@router.post("/tts")
async def text_to_speech(req: TTSRequest):
    try:
        audio_bytes = await edge_tts_service.synthesize(req.text)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
    return Response(content=audio_bytes, media_type="audio/mpeg")