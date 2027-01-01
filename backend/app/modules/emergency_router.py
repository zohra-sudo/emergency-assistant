
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.storage import memory
from app.integrations.emergency_extractor import extract_emergency_data
from app.integrations.emergency_flow import (
    COLLECTING,
    AWAITING_CONFIRMATION,
    start_emergency_flow,
    get_emergency_flow,
    save_pending_report,
)

logger = logging.getLogger("uvicorn.error")

router = APIRouter(
    prefix="/api/emergency",
    tags=["Emergency Reports"]
)


class EmergencyRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    latitude: float | None = None
    longitude: float | None = None


@router.post("/prepare")
def prepare_emergency_report(
    req: EmergencyRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Prépare un rapport à partir de l'historique d'Agent 1.
    Accessible uniquement aux utilisateurs authentifiés.
    """

    history = memory.get_history(req.session_id)

    if not history:
        raise HTTPException(
            status_code=404,
            detail="Aucun historique trouvé pour cette conversation."
        )

    flow = get_emergency_flow(
        current_user.id,
        req.session_id
    )

    if flow and flow["status"] == AWAITING_CONFIRMATION:
        return {
            "status": AWAITING_CONFIRMATION,
            "message": "Un rapport est déjà en attente de confirmation.",
            "report": flow["report"]
        }

    if flow and flow["status"] != COLLECTING:
        raise HTTPException(
            status_code=409,
            detail="Ce processus d'urgence est déjà terminé."
        )

    start_emergency_flow(
        current_user.id,
        req.session_id
    )

    try:
        extraction = extract_emergency_data(
            history=history,
            session_id=req.session_id,
            latitude=req.latitude,
            longitude=req.longitude
        )

    except Exception:
        logger.exception("Erreur de préparation du rapport.")

        raise HTTPException(
            status_code=500,
            detail="Impossible d'extraire les informations du rapport."
        )

    if not extraction["ready"]:
        return {
            "status": COLLECTING,
            "message": "Certaines informations sont manquantes.",
            "missing_fields": extraction["missing_fields"]
        }

    flow = save_pending_report(
        current_user.id,
        req.session_id,
        extraction["data"]
    )

    return {
        "status": AWAITING_CONFIRMATION,
        "message": "Veuillez vérifier les informations avant confirmation.",
        "report": flow["report"]
    }



from app.integrations.agent2_client import send_emergency_to_agent2
from app.integrations.emergency_flow import (
    SENT,
    CANCELLED,
    mark_report_sent,
    cancel_emergency_flow,
)


class ConfirmationRequest(BaseModel):
    session_id: str = Field(..., min_length=1)


@router.post("/confirm")
async def confirm_emergency_report(
    req: ConfirmationRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Envoie le rapport à Agent 2 après confirmation explicite.
    """

    flow = get_emergency_flow(
        current_user.id,
        req.session_id
    )

    if flow is None:
        raise HTTPException(
            status_code=404,
            detail="Aucun rapport en attente."
        )

    if flow["status"] != AWAITING_CONFIRMATION:
        raise HTTPException(
            status_code=409,
            detail="Le rapport n'est pas en attente de confirmation."
        )

    report = flow["report"]

    try:
        result = await send_emergency_to_agent2(report)

        mark_report_sent(
            current_user.id,
            req.session_id,
            result
        )

        return {
            "status": SENT,
            "message": "Agent 2 a traité le rapport.",
            "agent2_result": result
        }

    except Exception:
        logger.exception("Erreur lors de l'envoi à Agent 2.")

        raise HTTPException(
            status_code=502,
            detail="Impossible de transmettre le rapport à Agent 2."
        )


@router.post("/cancel")
def cancel_emergency_report(
    req: ConfirmationRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Annule le rapport avant son envoi à Agent 2.
    """

    try:
        cancel_emergency_flow(
            current_user.id,
            req.session_id
        )

        return {
            "status": CANCELLED,
            "message": "Le processus de rapport a été annulé."
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )
