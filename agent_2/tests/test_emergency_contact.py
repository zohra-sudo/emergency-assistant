
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from schemas.emergency import EmergencyRequest
from services.emergency_contact import contact_emergency_service


def test_emergency_contact():
    json_path = Path(__file__).parent / "emergency_test.json"

    with open(json_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    emergency = EmergencyRequest(**data)

    print("\n========== TEST CONTACT URGENCE ==========")

    result = contact_emergency_service(emergency)

    print("Statut :", result["status"])
    print("Message :", result["message"])
    print("JSON transmis :", result["sent"])

    if result.get("http_status"):
        print("Code HTTP :", result["http_status"])

    if result.get("response"):
        print("Réponse du service :", result["response"])

    print("==========================================")

    return result


if __name__ == "__main__":
    test_emergency_contact()
