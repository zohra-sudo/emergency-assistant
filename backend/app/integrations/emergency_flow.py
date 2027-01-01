
import logging
from typing import Any

logger = logging.getLogger("uvicorn.error")


# États possibles du processus d'urgence
COLLECTING = "COLLECTING"
AWAITING_CONFIRMATION = "AWAITING_CONFIRMATION"
SENT = "SENT"
CANCELLED = "CANCELLED"


# Stockage temporaire des processus d'urgence
# Chaque processus est associé à un utilisateur et une conversation
_emergency_flows: dict[tuple[str, str], dict[str, Any]] = {}


def _get_key(user_id: str, session_id: str) -> tuple[str, str]:
    return user_id, session_id


def start_emergency_flow(
    user_id: str,
    session_id: str
) -> dict:
    """
    Démarre un nouveau processus de collecte.
    """

    key = _get_key(user_id, session_id)

    if key in _emergency_flows:
        return _emergency_flows[key]

    flow = {
        "status": COLLECTING,
        "report": None,
        "agent2_result": None
    }

    _emergency_flows[key] = flow

    logger.info(
        "Processus d'urgence démarré pour user=%s conversation=%s",
        user_id,
        session_id
    )

    return flow


def get_emergency_flow(
    user_id: str,
    session_id: str
) -> dict | None:
    """
    Récupère le processus d'urgence d'un utilisateur.
    """

    return _emergency_flows.get(
        _get_key(user_id, session_id)
    )


def save_pending_report(
    user_id: str,
    session_id: str,
    report: dict
) -> dict:
    """
    Enregistre le rapport extrait en attente de confirmation.
    """

    key = _get_key(user_id, session_id)

    flow = _emergency_flows.get(key)

    if flow is None:
        flow = start_emergency_flow(user_id, session_id)

    if flow["status"] in (SENT, CANCELLED):
        raise ValueError(
            "Ce processus d'urgence est déjà terminé."
        )

    flow["report"] = report
    flow["status"] = AWAITING_CONFIRMATION

    logger.info(
        "Rapport prêt, en attente de confirmation."
    )

    return flow


def mark_report_sent(
    user_id: str,
    session_id: str,
    agent2_result: dict
) -> dict:
    """
    Marque le rapport comme envoyé après la réponse positive d'Agent 2.
    """

    key = _get_key(user_id, session_id)
    flow = _emergency_flows.get(key)

    if flow is None:
        raise ValueError(
            "Aucun processus d'urgence trouvé."
        )

    if flow["status"] != AWAITING_CONFIRMATION:
        raise ValueError(
            "Le rapport n'est pas en attente de confirmation."
        )

    flow["status"] = SENT
    flow["agent2_result"] = agent2_result

    logger.info(
        "Traitement du rapport terminé par Agent 2."
    )

    return flow


def cancel_emergency_flow(
    user_id: str,
    session_id: str
) -> dict:
    """
    Annule le processus d'urgence.
    """

    key = _get_key(user_id, session_id)
    flow = _emergency_flows.get(key)

    if flow is None:
        raise ValueError(
            "Aucun processus d'urgence trouvé."
        )

    if flow["status"] == SENT:
        raise ValueError(
            "Le rapport a déjà été transmis à Agent 2."
        )

    flow["status"] = CANCELLED
    flow["report"] = None

    logger.info(
        "Processus d'urgence annulé."
    )

    return flow
