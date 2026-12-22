import logging

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.ai.nodes.understand import understand_and_reply
from app.ai.safety.emergency import get_banner
from app.storage import memory

logger = logging.getLogger("uvicorn.error")
router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    reply: str
    banner: str | None
    speak_text: str
    intent: str
    scenario: str
    language: str


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    first = memory.is_first_message(req.session_id)

    try:
        result = understand_and_reply(memory.get_history(req.session_id), req.message)
    except Exception:
        # Affiche la vraie erreur (clé, modèle, URL, quota...) dans les logs Docker
        logger.exception("Erreur appel LLM")
        # Disponibilité : même si le LLM est indisponible, les numéros restent affichés
        result = {
            "intent": "other",
            "scenario": "inconnu",
            "language": "fr",
            "reply": "Le service IA est momentanément indisponible. Appelez le 141, le 15 ou le 112.",
        }

    banner = get_banner(result["language"]) if first else None
    memory.add_exchange(req.session_id, req.message, result["reply"])

    speak_text = f"{banner} {result['reply']}" if banner else result["reply"]
    return ChatResponse(
        reply=result["reply"],
        banner=banner,
        speak_text=speak_text,
        intent=result["intent"],
        scenario=result["scenario"],
        language=result["language"],
    )