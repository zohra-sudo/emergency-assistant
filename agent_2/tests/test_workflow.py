
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from graph.workflow import create_emergency_workflow


def test_workflow():

    json_path = Path(__file__).parent / "emergency_test.json"

    with open(json_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    workflow = create_emergency_workflow()

    print("\n========== EXECUTION AGENT 2 ==========")

    result = workflow.invoke({
        "raw_data": data
    })

    if result.get("error"):
        print("Erreur :", result["error"])

    print("\n========== RAPPORT ==========")
    print(result.get("generated_report"))

    print("\n========== CONTACT URGENCE ==========")
    print(result.get("emergency_response"))

    print("\n========== FIN ==========")


if __name__ == "__main__":
    test_workflow()
