
import logging

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.ai.nodes.understand import understand_and_reply
from app.ai.nodes.answer import answer_with_context
from app.ai.nodes.translate import translate_query_to_french
from app.ai.rag.rag_pipeline import run_rag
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
    logger.info("========== DEBUG CHAT ==========")
    logger.info("Message utilisateur : %s", req.message)
    logger.info("Intention détectée : %s", intent)
    logger.info("Langue détectée : %s", language)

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

    else:
        # Greeting, emergency_declaration, find_medical_service, other...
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
    )
