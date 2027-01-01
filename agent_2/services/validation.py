
from schemas.emergency import EmergencyRequest


def validate_emergency_data(data: dict) -> EmergencyRequest:
    """
    Valide les données reçues depuis Agent 1.
    """
    return EmergencyRequest.model_validate(data)
