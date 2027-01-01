
import logging
import os

import httpx

logger = logging.getLogger("uvicorn.error")

AGENT2_URL = os.getenv(
    "AGENT_2_URL",
    "http://agent_2:8000"
)


async def send_emergency_to_agent2(data: dict) -> dict:
    """
    Transmet un rapport d'urgence à Agent 2
    et retourne son résultat.
    """

    if not isinstance(data, dict):
        raise ValueError("Les données du rapport doivent être un dictionnaire.")

    required_fields = [
        "report_id",
        "conversation_id",
        "incident",
        "victims",
        "location",
        "reporter",
        "created_at"
    ]

    missing = [
        field for field in required_fields
        if field not in data
    ]

    if missing:
        raise ValueError(
            f"Champs manquants dans le rapport : {missing}"
        )

    url = f"{AGENT2_URL.rstrip('/')}/process-emergency"

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, json=data)
            response.raise_for_status()

            result = response.json()

            if not isinstance(result, dict):
                raise ValueError("Réponse invalide reçue d'Agent 2.")

            if result.get("status") != "SUCCESS":
                raise RuntimeError(
                    f"Agent 2 n'a pas confirmé le traitement : {result}"
                )

            logger.info(
                "Agent 2 a traité le rapport : %s",
                data["report_id"]
            )

            return result

    except httpx.HTTPStatusError as error:
        logger.exception(
            "Erreur HTTP retournée par Agent 2 : %s",
            error.response.status_code
        )
        raise

    except httpx.RequestError:
        logger.exception(
            "Impossible de contacter Agent 2."
        )
        raise
