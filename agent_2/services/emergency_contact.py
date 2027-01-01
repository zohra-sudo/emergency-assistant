
import os
import httpx
from schemas.emergency import EmergencyRequest


def contact_emergency_service(emergency: EmergencyRequest) -> dict:
    # Aucun service sélectionné
    if emergency.emergency_service is None:
        return {
            "status": "SKIPPED",
            "message": "Aucun service d'urgence sélectionné.",
            "sent": False
        }

    # Vérifier si l'URL du service est configurée
    emergency_url = os.getenv("EMERGENCY_API_URL")

    if not emergency_url:
        return {
            "status": "NOT_CONFIGURED",
            "message": "L'URL du service d'urgence n'est pas configurée.",
            "sent": False
        }

    # Préparer le JSON complet
    payload = emergency.model_dump(mode="json")

    try:
        response = httpx.post(
            emergency_url,
            json=payload,
            timeout=15.0
        )

        response.raise_for_status()

        return {
            "status": "SENT",
            "message": "Requête acceptée par le service d'urgence.",
            "sent": True,
            "http_status": response.status_code,
            "response": response.json() if response.content else None
        }

    except httpx.HTTPStatusError as error:
        return {
            "status": "HTTP_ERROR",
            "message": str(error),
            "sent": False,
            "http_status": error.response.status_code
        }

    except httpx.RequestError as error:
        return {
            "status": "CONNECTION_ERROR",
            "message": str(error),
            "sent": False
        }
