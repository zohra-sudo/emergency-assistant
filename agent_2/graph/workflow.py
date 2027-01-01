
from langgraph.graph import StateGraph, START, END

from graph.state import AgentState
from graph.nodes import (
    validation_node,
    analysis_node,
    report_node,
    emergency_contact_node
)


def route_after_validation(state: AgentState):
    if state.get("error"):
        return "error"

    return "continue"


def create_emergency_workflow():

    graph = StateGraph(AgentState)

    # Déclaration des nœuds
    graph.add_node("validation", validation_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("report", report_node)
    graph.add_node("emergency_contact", emergency_contact_node)

    # Définition du parcours
    graph.add_edge(START, "validation")

    graph.add_conditional_edges(
        "validation",
        route_after_validation,
        {
            "continue": "analysis",
            "error": END
        }
    )

    graph.add_edge("analysis", "report")
    graph.add_edge("report", "emergency_contact")
    graph.add_edge("emergency_contact", END)

    return graph.compile()
