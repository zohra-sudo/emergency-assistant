
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from schemas.emergency import EmergencyRequest


ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


def generate_emergency_report(emergency: EmergencyRequest) -> str:

    api_key = os.getenv("LLM_API_KEY")
    base_url = os.getenv("LLM_BASE_URL")
    model = os.getenv("LLM_MODEL")

    if not api_key:
        raise ValueError("LLM_API_KEY introuvable")

    if not base_url:
        raise ValueError("LLM_BASE_URL introuvable")

    if not model:
        raise ValueError("LLM_MODEL introuvable")

    # Connexion à Groq via le client compatible OpenAI
    client = OpenAI(
        api_key=api_key,
        base_url=base_url
    )

    emergency_json = emergency.model_dump_json(indent=2)

    instructions = """
    Tu es un assistant chargé de rédiger des rapports d'urgence.

    Rédige un rapport professionnel et structuré en français.

    Le rapport doit contenir :
    1. Identifiant du rapport.
    2. Identifiant de la conversation.
    3. Description de l'incident.
    4. Informations sur les victimes.
    5. État de conscience et respiration.
    6. Blessures signalées.
    7. Localisation.
    8. Informations sur le déclarant.
    9. Informations complémentaires.

    Règles :
    - Utilise uniquement les informations du JSON.
    - N'invente aucune donnée.
    - Ne donne aucun diagnostic médical.
    - Indique "Non renseigné" si une information manque.
    - Rédige en français.
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": instructions},
            {
                "role": "user",
                "content": f"Données de l'urgence :\n{emergency_json}"
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content or ""
