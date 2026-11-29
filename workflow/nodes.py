
import json
from time import perf_counter

from workflow.state import WorkflowState

from tools.case_evidence import build_evidence
from tools.source_index import build_source_index
from tools.agent_validation import validate_agent_output

from agents.ingredient_recipe_agent import (
    run_ingredient_recipe_agent
)

from agents.production_risk_agent import (
    run_production_risk_agent
)

from agents.compliance_verifier_agent import (
    run_compliance_verifier_agent
)


MAX_RECHECKS = 1


def log_execution(state, node, status, started):

    entry = {
        "node": node,
        "status": status,
        "duration_seconds": round(
            perf_counter() - started, 3
        )
    }

    return state.get("execution_log", []) + [entry]


def record_validation(state, agent_name, agent_output):

    validation = validate_agent_output(
        agent_output,
        state.get("source_index", {})
    )

    history = state.get("validation_history", []) + [
        {
            "agent": agent_name,
            "recheck_count": state.get("recheck_count", 0),
            "validation": validation
        }
    ]

    return validation, history


def collect_evidence_node(state: WorkflowState):

    started = perf_counter()

    try:

        evidence = build_evidence(state["case"])

        source_index = build_source_index(evidence)

        return {
            "evidence": evidence,
            "source_index": source_index,
            "validation_history": [],
            "workflow_status": "RUNNING",
            "recheck_count": 0,
            "recheck_target": "",
            "recheck_instructions": {},
            "errors": [],
            "review_status": "HUMAN_REVIEW_REQUIRED",
            "execution_log": log_execution(
                state, "evidence_processor",
                "SUCCESS", started
            )
        }

    except Exception as error:

        return {
            "workflow_status": "FAILED",
            "errors": [str(error)],
            "review_status": "HUMAN_REVIEW_REQUIRED",
            "execution_log": log_execution(
                state, "evidence_processor",
                "FAILED", started
            )
        }


def agent1_node(state: WorkflowState):

    started = perf_counter()

    instruction = state.get(
        "recheck_instructions", {}
    ).get("AGENT_1")

    result = run_ingredient_recipe_agent(
        state["evidence"],
        recheck_request=instruction
    )

    status = result["execution_status"]

    errors = list(state.get("errors", []))

    if status != "SUCCESS":

        errors.append(
            result.get("error", "Agent 1 failed")
        )

    validation, history = record_validation(
        state,
        "AGENT_1",
        result
    )

    return {
        "agent1_output": result,
        "agent1_validation": validation,
        "validation_history": history,

        "workflow_status": (
            "RUNNING" if status == "SUCCESS"
            else "FAILED"
        ),

        "errors": errors,

        "execution_log": log_execution(
            state, "agent1", status, started
        )
    }


def agent2_node(state: WorkflowState):

    started = perf_counter()

    instruction = state.get(
        "recheck_instructions", {}
    ).get("AGENT_2")

    result = run_production_risk_agent(
        state["evidence"],
        state["agent1_output"],
        recheck_request=instruction
    )

    status = result["execution_status"]

    errors = list(state.get("errors", []))

    if status != "SUCCESS":

        errors.append(
            result.get("error", "Agent 2 failed")
        )

    validation, history = record_validation(
        state,
        "AGENT_2",
        result
    )

    return {
        "agent2_output": result,
        "agent2_validation": validation,
        "validation_history": history,

        "workflow_status": (
            "RUNNING" if status == "SUCCESS"
            else "FAILED"
        ),

        "errors": errors,

        "execution_log": log_execution(
            state, "agent2", status, started
        )
    }


def agent3_node(state: WorkflowState):

    started = perf_counter()

    result = run_compliance_verifier_agent(
        state["evidence"],
        state["agent1_output"],
        state["agent2_output"],

        recheck_completed=(
            state.get("recheck_count", 0) > 0
        ),

        validation_reports={
            "AGENT_1": state.get("agent1_validation", {}),
            "AGENT_2": state.get("agent2_validation", {})
        }
    )

    status = result["execution_status"]

    errors = list(state.get("errors", []))

    if status != "SUCCESS":

        errors.append(
            result.get("error", "Agent 3 failed")
        )

    validation, history = record_validation(
        state,
        "AGENT_3",
        result
    )

    updates = {
        "agent3_output": result,
        "agent3_validation": validation,
        "validation_history": history,

        "workflow_status": (
            "RUNNING" if status == "SUCCESS"
            else "FAILED"
        ),

        "errors": errors,

        "execution_log": log_execution(
            state, "agent3", status, started
        )
    }

    # Preserve the latest successful verification
    # and its corresponding validation results.

    if status == "SUCCESS":

        updates["last_successful_verifier_output"] = result

        updates["last_successful_verifier_validation"] = (
            validation
        )

    return updates


def prepare_recheck_node(state: WorkflowState):

    requests = state["agent3_output"]["result"].get(
        "recheck_requests", []
    )

    instructions = {}

    # Preserve instructions for both agents.
    for agent in ["AGENT_1", "AGENT_2"]:

        relevant_requests = [
            request
            for request in requests
            if request["target_agent"] == agent
        ]

        if relevant_requests:

            instructions[agent] = json.dumps(
                relevant_requests,
                ensure_ascii=False
            )

    # Agent 1 must execute first if both
    # agents require a recheck.
    target = (
        "AGENT_1"
        if "AGENT_1" in instructions
        else "AGENT_2"
    )

    return {
        "recheck_count": (
            state.get("recheck_count", 0) + 1
        ),

        "recheck_target": target,

        "recheck_instructions": instructions,

        "execution_log": (
            state.get("execution_log", []) + [
                {
                    "node": "prepare_recheck",
                    "status": "SUCCESS",
                    "target": target,
                    "requested_agents": list(
                        instructions.keys()
                    ),
                    "requests": requests
                }
            ]
        )
    }


def final_report_node(state: WorkflowState):

    failed = state.get("workflow_status") == "FAILED"

    verifier = state.get("agent3_output", {})

    using_previous_verification = False

    if failed:

        previous_verifier = state.get(
            "last_successful_verifier_output", {}
        )

        findings = previous_verifier.get("result", {})

        using_previous_verification = bool(findings)

    else:

        findings = verifier.get("result", {})

    validation_reports = {
        "AGENT_1": state.get("agent1_validation", {}),
        "AGENT_2": state.get("agent2_validation", {}),
        "AGENT_3": state.get("agent3_validation", {})
    }

    unresolved_validation_issues = []

    for agent, validation in validation_reports.items():

        validation_status = validation.get(
            "status", "NOT_VALIDATED"
        )

        if validation_status != "CHECKS_PASSED":

            unresolved_validation_issues.append({
                "agent": agent,
                "status": validation_status,
                "details": validation
            })

    if failed:

        evidence_validation_status = "VALIDATION_INCOMPLETE"

    elif unresolved_validation_issues:

        evidence_validation_status = "REVIEW_REQUIRED"

    else:

        evidence_validation_status = "CHECKS_PASSED"

    report = {
        "case_id": state.get("case", {}).get(
            "case_id", "UNASSIGNED"
        ),

        "trigger_type": state.get("case", {}).get(
            "trigger_type", "unknown"
        ),

        "workflow_status": (
            "FAILED" if failed else "COMPLETED"
        ),

        "verification_status": (
            "FINAL_VERIFICATION_INCOMPLETE"
            if failed
            else "VERIFICATION_COMPLETED"
        ),

        "using_previous_verification":
            using_previous_verification,

        "previous_verifier_output": (
            state.get("last_successful_verifier_output")
            if using_previous_verification
            else None
        ),

        "findings_status": (
            "PRELIMINARY_REQUIRES_REVERIFICATION"
            if using_previous_verification
            else "UNAVAILABLE"
            if failed
            else "AI_FINDINGS_REQUIRE_EVIDENCE_REVIEW"
            if unresolved_validation_issues
            else "VERIFIED_BY_AI"
        ),

        "overall_assessment": (
            "INSUFFICIENT_EVIDENCE"
            if failed
            else findings.get(
                "overall_assessment",
                "INSUFFICIENT_EVIDENCE"
            )
        ),

        "label_verifications": findings.get(
            "label_verifications", []
        ),

        "label_discrepancies": findings.get(
            "label_discrepancies", []
        ),

        "recommended_actions": findings.get(
            "recommended_actions", []
        ),

        "missing_evidence": findings.get(
            "missing_evidence", []
        ),

        "uncertainties": findings.get(
            "uncertainties", []
        ),

        "recheck_count": state.get(
            "recheck_count", 0
        ),

        "unresolved_recheck_requests": findings.get(
            "recheck_requests", []
        ),

        "agent1_output": state.get("agent1_output"),
        "agent2_output": state.get("agent2_output"),
        "agent3_output": state.get("agent3_output"),

        "evidence_validation_status":
            evidence_validation_status,

        "validation_reports":
            validation_reports,

        "unresolved_validation_issues":
            unresolved_validation_issues,

        "validation_history":
            state.get("validation_history", []),

        "previous_verifier_validation": (
            state.get("last_successful_verifier_validation")
            if using_previous_verification
            else None
        ),

        "registered_source_count": len(
            state.get("source_index", {})
        ),

        "errors": state.get("errors", []),

        "execution_log": state.get(
            "execution_log", []
        ),

        "review_status": "HUMAN_REVIEW_REQUIRED",

        "production_release_authorized": False
    }

    return {
        "final_report": report,
        "workflow_status": report["workflow_status"],
        "review_status": "HUMAN_REVIEW_REQUIRED"
    }
