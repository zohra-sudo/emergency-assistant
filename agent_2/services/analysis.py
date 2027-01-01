
from schemas.emergency import EmergencyRequest


def analyze_emergency(emergency: EmergencyRequest) -> dict:
    """
    Extrait les informations importantes de l'urgence.
    """

    victims = []

    for victim in emergency.victims:
        victims.append({
            "description": victim.description,
            "conscious": victim.conscious,
            "breathing": victim.breathing,
            "injuries": victim.injuries,
            "additional_information": victim.additional_information
        })

    return {
        "incident_type": emergency.incident.type,
        "incident_description": emergency.incident.description,
        "victims_count": len(emergency.victims),
        "victims": victims,
        "location": emergency.location.model_dump(),
        "emergency_service": (
            emergency.emergency_service.model_dump()
            if emergency.emergency_service else None
        )
    }
