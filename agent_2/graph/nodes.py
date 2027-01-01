
from graph.state import AgentState

from services.validation import validate_emergency_data
from services.analysis import analyze_emergency
from services.report_generator import generate_emergency_report
from services.emergency_contact import contact_emergency_service


def validation_node(state: AgentState):
    try:
        emergency = validate_emergency_data(state["raw_data"])

        print("Validation réussie.")

        return {
            "emergency_data": emergency,
            "error": None
        }

    except Exception as error:
        return {
            "error": str(error)
        }


def analysis_node(state: AgentState):
    emergency = state["emergency_data"]

    analysis = analyze_emergency(emergency)

    print("Analyse terminée.")

    return {
        "analysis": analysis
    }


def report_node(state: AgentState):
    try:
        report = generate_emergency_report(
            state["emergency_data"]
        )

        print("Rapport généré.")

        return {
            "generated_report": report
        }

    except Exception as error:
        print("Erreur génération rapport :", error)

        return {
            "generated_report": None,
            "error": str(error)
        }


def emergency_contact_node(state: AgentState):
    result = contact_emergency_service(
        state["emergency_data"]
    )

    print("Traitement du contact terminé.")

    return {
        "emergency_response": result
    }
