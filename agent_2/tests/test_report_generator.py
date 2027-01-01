
import json
import sys
from pathlib import Path

# Ajouter le dossier agent_2 au chemin Python
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from schemas.emergency import EmergencyRequest
from services.report_generator import generate_emergency_report


def test_report_generation():

    # Charger le JSON manuel
    json_path = Path(__file__).parent / "emergency_test.json"

    with open(json_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    # Valider le JSON
    emergency = EmergencyRequest(**data)

    print("\n========== VALIDATION ==========")
    print("JSON valide !")

    # Générer le rapport
    print("\nGénération du rapport en cours...")

    report = generate_emergency_report(emergency)

    print("\n========== RAPPORT GÉNÉRÉ ==========\n")
    print(report)
    print("\n====================================")

    return report


if __name__ == "__main__":
    try:
        test_report_generation()

    except Exception as error:
        print("\nERREUR :", error)
