
import json
from pathlib import Path
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from schemas.emergency import EmergencyRequest


# Chemin du JSON manuel
json_path = Path(__file__).parent / "emergency_test.json"

# Lecture du fichier
with open(json_path, "r", encoding="utf-8") as file:
    data = json.load(file)

# Validation
try:
    emergency = EmergencyRequest(**data)

    print(" JSON VALIDE !")
    print("\nDonnées validées :")
    print(emergency.model_dump_json(indent=4))

    # Vérification de la règle métier
    if emergency.emergency_service is not None:
        print("\nService d'urgence détecté :", emergency.emergency_service.name)
    else:
        print("\nAucun service d'urgence : rapport uniquement.")

except Exception as e:
    print(" ERREUR DE VALIDATION :")
    print(e)
