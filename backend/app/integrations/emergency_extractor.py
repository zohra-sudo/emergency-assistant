
import json
import logging
import uuid
from datetime import datetime, timezone

from app.ai.llm.client import chat_json

logger = logging.getLogger("uvicorn.error")


EXTRACTION_PROMPT = """
Tu es un extracteur de données pour un rapport d'urgence au Maroc.

Extrais uniquement les informations explicitement communiquées
par l'utilisateur dans l'historique fourni.

RÈGLES STRICTES :
- N'invente aucune information.
- Ne déduis jamais l'état de conscience ou la respiration.
- Si une information est inconnue, utilise null.
- N'invente ni le nom, ni le téléphone du déclarant.
- N'invente pas de service d'urgence.
- Si plusieurs victimes sont mentionnées, extrais-les séparément.
- La date de l'incident doit être une date ISO 8601.
- N'utilise pas la date actuelle pour remplacer une date inconnue.
- Le type et la description de l'incident doivent rester fidèles
  aux informations communiquées.
- Les coordonnées GPS ne doivent pas être extraites du texte.

Réponds UNIQUEMENT avec un JSON valide respectant cette structure :

{
    "incident": {
        "type": null,
        "description": null,
        "date": null
    },
    "victims": [
        {
            "description": null,
            "conscious": null,
            "breathing": null,
            "injuries": [],
            "additional_information": null
        }
    ],
    "location": {
        "address": null
    },
    "reporter": {
        "name": null,
        "phone": null,
        "relation": null
    },
    "additional_information": null
}

Pour conscious et breathing, utilise uniquement true, false ou null.
"""


def extract_emergency_data(
    history: list[dict],
    session_id: str,
    latitude: float | None = None,
    longitude: float | None = None
) -> dict:

    if not history:
        raise ValueError("L'historique de conversation est vide.")

    # On ne transmet au LLM que les messages de l'utilisateur.
    user_history = [
        message
        for message in history
        if message.get("role") == "user"
    ]

    if not user_history:
        raise ValueError("Aucun message utilisateur à analyser.")

    # Vérification des coordonnées reçues depuis ChatRequest.
    if (latitude is None) != (longitude is None):
        raise ValueError(
            "La latitude et la longitude doivent être fournies ensemble."
        )

    if latitude is not None:
        if (
            isinstance(latitude, bool)
            or not isinstance(latitude, (int, float))
            or not -90 <= latitude <= 90
        ):
            raise ValueError("Latitude invalide.")

        if (
            isinstance(longitude, bool)
            or not isinstance(longitude, (int, float))
            or not -180 <= longitude <= 180
        ):
            raise ValueError("Longitude invalide.")

    messages = [
        {"role": "system", "content": EXTRACTION_PROMPT},
        {
            "role": "user",
            "content": (
                "Historique de la conversation :\n"
                + json.dumps(user_history, ensure_ascii=False)
            )
        }
    ]

    try:
        raw = chat_json(messages)
        extracted = json.loads(raw)

        if not isinstance(extracted, dict):
            raise ValueError("Réponse JSON invalide.")

        incident = extracted.get("incident")
        victims = extracted.get("victims")
        location = extracted.get("location")
        reporter = extracted.get("reporter")

        if not isinstance(incident, dict):
            incident = {}

        if not isinstance(victims, list):
            victims = []

        if not isinstance(location, dict):
            location = {}

        if not isinstance(reporter, dict):
            reporter = {}

        missing_fields = []

        # Informations obligatoires sur l'incident.
        if not incident.get("type"):
            missing_fields.append("incident.type")

        if not incident.get("description"):
            missing_fields.append("incident.description")

        incident_date = incident.get("date")

        if not incident_date:
            missing_fields.append("incident.date")
        else:
            try:
                if not isinstance(incident_date, str):
                    raise ValueError()

                datetime.fromisoformat(
                    incident_date.replace("Z", "+00:00")
                )
            except (ValueError, TypeError):
                missing_fields.append("incident.date")

        # Au moins une victime avec une description.
        if not victims:
            missing_fields.append("victims[0].description")
        else:
            for index, victim in enumerate(victims):
                if (
                    not isinstance(victim, dict)
                    or not victim.get("description")
                ):
                    missing_fields.append(
                        f"victims[{index}].description"
                    )

        # Les coordonnées GPS proviennent de ChatRequest.
        if latitude is None:
            missing_fields.append("location.latitude")

        if longitude is None:
            missing_fields.append("location.longitude")

        # Construction de la localisation sans inventer les coordonnées.
        final_location = {
            "latitude": latitude,
            "longitude": longitude,
            "address": location.get("address")
        }

        # Données conformes au schéma d'Agent 2.
        payload = {
            "report_id": f"REP-{uuid.uuid4().hex[:8].upper()}",
            "conversation_id": session_id,
            "emergency_service": None,
            "incident": incident,
            "victims": victims,
            "location": final_location,
            "reporter": {
                "name": reporter.get("name"),
                "phone": reporter.get("phone"),
                "relation": reporter.get("relation")
            },
            "additional_information": extracted.get(
                "additional_information"
            ),
            "status": "PENDING",
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        return {
            "ready": len(missing_fields) == 0,
            "missing_fields": missing_fields,
            "data": payload
        }

    except Exception:
        logger.exception(
            "Erreur lors de l'extraction des données d'urgence"
        )
        raise
