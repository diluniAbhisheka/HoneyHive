
from time import perf_counter

from tools.case_evidence import build_evidence
from tools.source_index import build_source_index
from tools.agent_validation import validate_agent_output

from baseline.single_agent import run_single_agent


def run_baseline_pipeline(case: dict) -> dict:

    started = perf_counter()

    execution_log = []
    errors = []

    evidence = {}
    source_index = {}

    agent_output = None
    validation = {}

    workflow_status = "FAILED"

    def log_execution(node, status, node_started):

        execution_log.append({
            "node": node,
            "status": status,
            "duration_seconds": round(
                perf_counter() - node_started, 3
            )
        })

    try:

        # --------------------------------
        # STEP 1: COLLECT ORIGINAL EVIDENCE
        # --------------------------------

        node_started = perf_counter()

        evidence = build_evidence(case)

        source_index = build_source_index(evidence)

        log_execution(
            "evidence_processor",
            "SUCCESS",
            node_started
        )

        # --------------------------------
        # STEP 2: EXECUTE SINGLE AGENT
        # --------------------------------

        node_started = perf_counter()

        agent_output = run_single_agent(evidence)

        agent_status = agent_output.get(
            "execution_status", "FAILED"
        )

        log_execution(
            "single_agent",
            agent_status,
            node_started
        )

        if agent_status != "SUCCESS":

            errors.append(
                agent_output.get(
                    "error",
                    "Single-agent execution failed."
                )
            )

        # --------------------------------
        # STEP 3: VALIDATE AGENT OUTPUT
        # --------------------------------

        node_started = perf_counter()

        validation = validate_agent_output(
            agent_output,
            source_index
        )

        log_execution(
            "evidence_validation",
            validation.get(
                "status", "NOT_VALIDATED"
            ),
            node_started
        )

        if agent_status == "SUCCESS":

            workflow_status = "COMPLETED"

        if validation.get("status") == "VALIDATION_FAILED":

            errors.append(
                validation.get(
                    "error",
                    "Evidence validation failed."
                )
            )

    except Exception as error:

        errors.append(str(error))

        workflow_status = "FAILED"

        log_execution(
            "pipeline_exception",
            "FAILED",
            node_started
        )

    # --------------------------------
    # STEP 4: DETERMINE FINAL STATUS
    # --------------------------------

    failed = workflow_status == "FAILED"

    validation_status = validation.get(
        "status", "NOT_VALIDATED"
    )

    if failed:

        evidence_validation_status = (
            "VALIDATION_INCOMPLETE"
        )

        findings_status = "UNAVAILABLE"

    elif validation_status == "CHECKS_PASSED":

        evidence_validation_status = "CHECKS_PASSED"

        findings_status = "VERIFIED_BY_AI"

    else:

        evidence_validation_status = "REVIEW_REQUIRED"

        findings_status = (
            "AI_FINDINGS_REQUIRE_EVIDENCE_REVIEW"
        )

    findings = {}

    if not failed and agent_output:

        findings = agent_output.get("result", {})

    unresolved_validation_issues = []

    if validation_status != "CHECKS_PASSED":

        unresolved_validation_issues.append({
            "agent": "SINGLE_AGENT",
            "status": validation_status,
            "details": validation
        })

    # Preserve evidence collection gaps.

    missing_evidence = list(dict.fromkeys(
        evidence.get("missing_evidence", [])
        + findings.get("missing_evidence", [])
    ))

    # --------------------------------
    # STEP 5: GENERATE FINAL QA REPORT
    # --------------------------------

    report = {

        "case_id": case.get(
            "case_id", "UNASSIGNED"
        ),

        "trigger_type": case.get(
            "trigger_type", "unknown"
        ),

        "architecture": "SINGLE_AGENT",

        "model": (
            agent_output.get("model")
            if agent_output else None
        ),

        "workflow_status": workflow_status,

        "verification_status": (
            "FINAL_VERIFICATION_INCOMPLETE"
            if failed
            else "VERIFICATION_COMPLETED"
        ),

        "findings_status": findings_status,

        "overall_assessment": (
            "INSUFFICIENT_EVIDENCE"
            if failed
            else findings.get(
                "overall_assessment",
                "INSUFFICIENT_EVIDENCE"
            )
        ),

        # Ingredient findings

        "specification_analyses": findings.get(
            "specification_analyses", []
        ),

        "affected_products": findings.get(
            "affected_products", []
        ),

        "substitution_concerns": findings.get(
            "substitution_concerns", []
        ),

        # Production findings

        "production_line_impacts": findings.get(
            "production_line_impacts", []
        ),

        "cross_contact_risks": findings.get(
            "cross_contact_risks", []
        ),

        "cleaning_assessments": findings.get(
            "cleaning_assessments", []
        ),

        # Label findings

        "label_verifications": findings.get(
            "label_verifications", []
        ),

        "label_discrepancies": findings.get(
            "label_discrepancies", []
        ),

        "additional_findings": findings.get(
            "additional_findings", []
        ),

        "recommended_actions": findings.get(
            "recommended_actions", []
        ),

        "missing_evidence": missing_evidence,

        "uncertainties": findings.get(
            "uncertainties", []
        ),

        "summary": findings.get("summary", ""),

        # Evidence validation

        "evidence_validation_status":
            evidence_validation_status,

        "validation_reports": {
            "SINGLE_AGENT": validation
        },

        "unresolved_validation_issues":
            unresolved_validation_issues,

        "validation_history": [
            {
                "agent": "SINGLE_AGENT",
                "recheck_count": 0,
                "validation": validation
            }
        ] if validation else [],

        "registered_source_count": len(
            source_index
        ),

        # Baseline does not perform rechecks

        "recheck_count": 0,

        "unresolved_recheck_requests": [],

        "using_previous_verification": False,

        "previous_verifier_output": None,

        "previous_verifier_validation": None,

        # Execution information

        "agent_output": agent_output,

        "errors": errors,

        "execution_log": execution_log,

        "total_duration_seconds": round(
            perf_counter() - started, 3
        ),

        # Mandatory safety controls

        "review_status": "HUMAN_REVIEW_REQUIRED",

        "production_release_authorized": False
    }

    return report
