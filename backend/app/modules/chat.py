
import logging
import json
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, model_validator

from app.ai.nodes.understand import understand_and_reply
from app.ai.nodes.answer import answer_with_context
from app.ai.nodes.translate import translate_query_to_french
from app.ai.rag.rag_pipeline import run_rag
from app.ai.safety.emergency import get_banner
from app.storage import memory
from app.integrations.mcp_client import get_mcp_tools

from app.core.deps import get_optional_user
from app.db.models import User

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1, max_length=2000)
    latitude: float | None = None
    longitude: float | None = None

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError(
                "La latitude et la longitude doivent être fournies ensemble."
            )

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


@router.post("", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    current_user: User | None = Depends(get_optional_user)
) -> ChatResponse:
    
    
    logger.info("TYPE REQ : %s", type(req))
    logger.info("VALEUR REQ : %s", req)


    first = memory.is_first_message(req.session_id)

    # 1. Comprendre le message de l'utilisateur
    try:
        result = understand_and_reply(
            memory.get_history(req.session_id),
            req.message
        )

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
    logger.info("INTENT : %s", result["intent"])
    logger.info("SCENARIO : %s", result["scenario"])
    logger.info("LANGUAGE : %s", result["language"])
    logger.info("SERVICE CATEGORY : %s", result.get("service_category"))
    logger.info("========== DEBUG CHAT ==========")
    logger.info("Message utilisateur : %s", req.message)
    logger.info("Intention détectée : %s", intent)
    logger.info("Langue détectée : %s", language)

    places_data = []
    # 2. Générer la réponse selon l'intention
    should_use_rag = intent in (
        "first_aid_question",
        "emergency_declaration"
    )

    if should_use_rag:

        try:
            logger.info("1. Début de la traduction")
            # 1. Traduire la question si elle est en arabe ou en darija
            retrieval_question = translate_query_to_french(
                question=req.message,
                language=language
            )

            logger.info("2. Question traduite : %s", retrieval_question)
            logger.info("3. Début de la recherche Qdrant")

            # 2. Effectuer la recherche avec la question française
            rag_result = run_rag(retrieval_question)

            logger.info("4. Recherche RAG terminée")
            logger.info("Sources récupérées : %s", rag_result.get("sources"))

            logger.info("5. Début de la génération de réponse")

            # 3. Génération de la réponse à partir du contexte récupéré
            reply = answer_with_context(
                question=req.message,
                context=rag_result["context"],
                language=language
            )

            logger.info("6. Réponse générée")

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

        if req.latitude is None or req.longitude is None:
            reply = (
                "Pour rechercher les services à proximité, "
                "veuillez autoriser le partage de votre position."
            )

        elif not service_category:
            reply = "Quel type de service recherchez-vous ?"

        else:
            try:
                logger.info("Début de la recherche MCP")
                logger.info("Catégorie recherchée : %s", service_category)
                logger.info(
                    "Coordonnées : latitude=%s, longitude=%s",
                    req.latitude,
                    req.longitude
                )

                # Récupérer les outils disponibles
                tools = await get_mcp_tools()

                # Identifier l'outil de recherche à proximité
                nearby_tool = next(
                    (
                        tool for tool in tools
                        if tool.name == "search_nearby_places"
                    ),
                    None
                )

                if nearby_tool is None:
                    raise RuntimeError(
                        "Outil search_nearby_places introuvable."
                    )

                # Appeler le serveur MCP
                nearby_result = await nearby_tool.ainvoke({
                    "latitude": req.latitude,
                    "longitude": req.longitude,
                    "category": service_category,
                    "radius": 3000,
                    "limit": 10
                })

                logger.info("RESULTAT MCP : %s", nearby_result)
                logger.info("TYPE RESULTAT MCP : %s", type(nearby_result))

                # Réponse temporaire pour vérifier l'appel MCP
                # Extraire le contenu JSON retourné par MCP
                mcp_text = next(
                    (
                        item["text"]
                        for item in nearby_result
                        if isinstance(item, dict) and item.get("type") == "text"
                    ),
                    None
                )

                if not mcp_text:
                    raise ValueError("Aucun contenu reçu du serveur MCP.")

                data = json.loads(mcp_text)
                places_data = data.get("places", [])

                if not data.get("success"):
                    reply = "La recherche des établissements a échoué."

                else:
                    places = data.get("places", [])
                    count = data.get("count", len(places))

                    if not places:
                        reply = (
                            "Aucun établissement correspondant n'a été trouvé "
                            "dans un rayon de 3 km."
                        )

                    else:
                        
                        reply = (
                            f"J'ai trouvé {count} établissement(s) "
                            f"correspondant(s) à votre recherche. "
                            "Voici les établissements à proximité :"
                        )
            except Exception:
                logger.exception("Erreur lors de la recherche MCP")

                reply = (
                    "Je ne parviens pas à rechercher les services "
                    "à proximité pour le moment. "
                    "En cas d'urgence, contactez les secours."
                )

    else:
        reply = result["reply"]

    # 3. Afficher le bandeau au premier message
    # ou à chaque déclaration explicite d'urgence
    banner = (
        get_banner(language)
        if first or intent == "emergency_declaration"
        else None
    )

    # 4. Sauvegarder l'échange dans l'historique
    memory.add_exchange(req.session_id, req.message, reply)

    # 5. Préparer le texte destiné à la synthèse vocale
    speak_text = f"{banner} {reply}" if banner else reply

    return ChatResponse(
        reply=reply,
        banner=banner,
        speak_text=speak_text,
        intent=intent,
        scenario=result["scenario"],
        language=language,
        places=places_data,
    )
