
from langgraph.graph import StateGraph, START, END

from workflow.state import WorkflowState

from workflow.nodes import (
    MAX_RECHECKS,
    collect_evidence_node,
    agent1_node,
    agent2_node,
    agent3_node,
    prepare_recheck_node,
    final_report_node
)


def after_evidence(state):

    if state.get("workflow_status") == "FAILED":
        return "final_report"

    return "agent1"


def after_agent1(state):

    if state.get("workflow_status") == "FAILED":
        return "final_report"

    return "agent2"


def after_agent2(state):

    if state.get("workflow_status") == "FAILED":
        return "final_report"

    return "agent3"


def after_agent3(state):

    if state.get("workflow_status") == "FAILED":
        return "final_report"

    result = state["agent3_output"]["result"]

    requests = result.get("recheck_requests", [])

    count = state.get("recheck_count", 0)

    if requests and count < MAX_RECHECKS:
        return "prepare_recheck"

    return "final_report"


def route_recheck(state):

    if state.get("recheck_target") == "AGENT_1":
        return "agent1"

    return "agent2"


def build_workflow():

    graph = StateGraph(WorkflowState)

    # Register workflow nodes
    graph.add_node(
        "collect_evidence", collect_evidence_node
    )

    graph.add_node("agent1", agent1_node)
    graph.add_node("agent2", agent2_node)
    graph.add_node("agent3", agent3_node)

    graph.add_node(
        "prepare_recheck", prepare_recheck_node
    )

    graph.add_node(
        "final_report", final_report_node
    )

    # Starting point
    graph.add_edge(START, "collect_evidence")

    # Conditional routing
    graph.add_conditional_edges(
        "collect_evidence",
        after_evidence,
        {
            "agent1": "agent1",
            "final_report": "final_report"
        }
    )

    graph.add_conditional_edges(
        "agent1",
        after_agent1,
        {
            "agent2": "agent2",
            "final_report": "final_report"
        }
    )

    graph.add_conditional_edges(
        "agent2",
        after_agent2,
        {
            "agent3": "agent3",
            "final_report": "final_report"
        }
    )

    graph.add_conditional_edges(
        "agent3",
        after_agent3,
        {
            "prepare_recheck": "prepare_recheck",
            "final_report": "final_report"
        }
    )

    graph.add_conditional_edges(
        "prepare_recheck",
        route_recheck,
        {
            "agent1": "agent1",
            "agent2": "agent2"
        }
    )

    # Ending point
    graph.add_edge("final_report", END)

    return graph.compile()


workflow = build_workflow()
