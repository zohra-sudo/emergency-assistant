import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.ai.nodes.understand import understand_and_reply
from app.ai.nodes.answer import answer_with_context
from app.ai.nodes.translate import translate_query_to_french
from app.ai.rag.rag_pipeline import run_rag
from app.ai.safety.emergency import get_banner
from app.core.deps import get_optional_user  # vérifier le nom dans deps.py
from app.db.session import get_db
from app.integrations.mcp_client import get_mcp_tools
from app.modules.conversations import get_owned, load_messages, save_exchange
from app.storage import memory

from app.core.deps import get_optional_user
from app.db.models import User

from app.integrations.emergency_extractor import extract_emergency_data

from app.integrations.emergency_flow import (
    COLLECTING,
    AWAITING_CONFIRMATION,
    start_emergency_flow,
    get_emergency_flow,
    save_pending_report,
)

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1, max_length=2000)
    latitude: float | None = None
    longitude: float | None = None
    conversation_id: str | None = None  # utilisateurs connectés

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("La latitude et la longitude doivent être fournies ensemble.")
        if self.latitude is not None:
            if not -90 <= self.latitude <= 90:
                raise ValueError("Latitude invalide.")
            if not -180 <= self.longitude <= 180:
                raise ValueError("Longitude invalide.")
        return self


class PlaceResponse(BaseModel):
    name: str
    latitude: float
    longitude: float
    address: str | None = None
    distance_km: float | None = None
    map_url: str | None = None
    phone: str | None = None
    opening_hours: str | None = None


class ChatResponse(BaseModel):
    reply: str
    banner: str | None
    speak_text: str
    intent: str
    scenario: str
    language: str
    places: list[PlaceResponse] = Field(default_factory=list)
    conversation_id: str | None = None


@router.post("", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    request: Request,
    user=Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ChatResponse:

    # Jeton envoyé mais refusé : le frontend doit le renouveler
    if user is None and request.headers.get("authorization"):
        raise HTTPException(401, "Session expirée")

    # 0. Historique : base de données si connecté, mémoire sinon
    user_id = user.id if user else None
    conversation_id = req.conversation_id if user else None

    if user is None:
        first = memory.is_first_message(req.session_id)
        history = memory.get_history(req.session_id)
    else:
        first = conversation_id is None
        history = []
        if conversation_id:
            try:
                get_owned(db, conversation_id, user_id)  # 404 si pas la sienne
                history = [
                    {
                        "role": "user" if m.sender_type == "USER" else "assistant",
                        "content": m.content,
                    }
                    for m in load_messages(db, conversation_id)[-20:]
                ]
            except SQLAlchemyError:
                db.rollback()
                logger.exception("Lecture de l'historique impossible")

    # 1. Comprendre le message
    try:
        result = understand_and_reply(history, req.message)
    except Exception:
        logger.exception("Erreur lors de la compréhension du message")
        result = {
            "intent": "other",
            "scenario": "inconnu",
            "language": "fr",
            "reply": (
                "Le service IA est momentanément indisponible. "
                "En cas d'urgence, appelez le 141, le 15 ou le 112."
            ),
        }

    intent = result["intent"]
    language = result["language"]
    logger.info("Intention : %s | Scénario : %s | Langue : %s",
                intent, result["scenario"], language)

    places_data = []

    # 2. Générer la réponse selon l'intention
    if intent in ("first_aid_question", "emergency_declaration"):
        try:
            retrieval_question = translate_query_to_french(
                question=req.message, language=language)
            rag_result = run_rag(retrieval_question)
            logger.info("Sources récupérées : %s", rag_result.get("sources"))
            reply = answer_with_context(
                question=req.message,
                context=rag_result["context"],
                language=language)
        except Exception:
            logger.exception("Erreur lors de l'exécution du RAG")
            reply = (
                "Je ne parviens pas à consulter les informations "
                "nécessaires pour répondre. "
                "En cas de danger immédiat, appelez les secours : "
                "141, 15 ou 112."
            )

    elif intent == "find_medical_service":
        service_category = result.get("service_category")

        if req.latitude is None:
            reply = ("Pour rechercher les services à proximité, "
                     "veuillez autoriser le partage de votre position.")
        elif not service_category:
            reply = "Quel type de service recherchez-vous ?"
        else:
            try:
                tools = await get_mcp_tools()
                nearby_tool = next(
                    (t for t in tools if t.name == "search_nearby_places"), None)
                if nearby_tool is None:
                    raise RuntimeError("Outil search_nearby_places introuvable.")

                nearby_result = await nearby_tool.ainvoke({
                    "latitude": req.latitude,
                    "longitude": req.longitude,
                    "category": service_category,
                    "radius": 3000,
                    "limit": 10,
                })
                mcp_text = next(
                    (item["text"] for item in nearby_result
                     if isinstance(item, dict) and item.get("type") == "text"),
                    None)
                if not mcp_text:
                    raise ValueError("Aucun contenu reçu du serveur MCP.")

                data = json.loads(mcp_text)
                places_data = data.get("places", [])

                if not data.get("success"):
                    reply = "La recherche des établissements a échoué."
                elif not places_data:
                    reply = ("Aucun établissement correspondant n'a été trouvé "
                             "dans un rayon de 3 km.")
                else:
                    count = data.get("count", len(places_data))
                    reply = (f"J'ai trouvé {count} établissement(s) correspondant(s) "
                             "à votre recherche. Voici les établissements à proximité :")
            except Exception:
                logger.exception("Erreur lors de la recherche MCP")
                reply = ("Je ne parviens pas à rechercher les services à proximité "
                         "pour le moment. En cas d'urgence, contactez les secours.")

    else:
        reply = result["reply"]

    # 3. Bandeau au premier message ou à chaque déclaration d'urgence
    banner = (get_banner(language)
              if first or intent == "emergency_declaration" else None)

    # 4. Sauvegarder l'échange
    if user is None:
        memory.add_exchange(req.session_id, req.message, reply)
    else:
        try:
            conversation_id = save_exchange(
                db, user_id, conversation_id, req.message, reply, language,
                meta={"places": places_data} if places_data else None)
        except SQLAlchemyError:
            db.rollback()
            logger.exception("Enregistrement de l'échange impossible")

    speak_text = f"{banner} {reply}" if banner else reply

    return ChatResponse(
        reply=reply,
        banner=banner,
        speak_text=speak_text,
        intent=intent,
        scenario=result["scenario"],
        language=language,
        places=places_data,
        conversation_id=conversation_id,
        
    )
