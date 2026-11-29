"""Simulated assessment service using actual repository fixtures and schemas."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

from tools.agent_validation import validate_agent_output
from tools.case_evidence import build_evidence
from tools.data_loader import load_dataset
from tools.source_index import build_source_index

ROOT_DIR = Path(__file__).resolve().parents[2]
FIXTURES_DIR = ROOT_DIR / "test_fixtures"
EVAL_RESULTS_DIR = ROOT_DIR / "evaluation_results"
DEV_CASES_PATH = ROOT_DIR / "data" / "cases" / "development_cases.json"


def load_reference_data() -> dict:
    """Load repository reference tables safely for UI dropdowns and lookups."""
    data = load_dataset(include_scenarios=False)
    dev_cases = []
    if DEV_CASES_PATH.is_file():
        try:
            dev_cases = json.loads(DEV_CASES_PATH.read_text(encoding="utf-8"))
        except Exception:
            dev_cases = []
    data["development_cases"] = dev_cases
    data["allergen_map"] = {
        a["allergen_id"]: a for a in data.get("allergens", [])
    }
    data["product_map"] = {
        p["product_id"]: p for p in data.get("products", [])
    }
    data["ingredient_map"] = {
        i["ingredient_id"]: i for i in data.get("ingredients", [])
    }
    data["supplier_map"] = {
        s["supplier_id"]: s for s in data.get("suppliers", [])
    }
    data["line_map"] = {
        ln["production_line_id"]: ln for ln in data.get("production_lines", [])
    }
    return data


def _load_dev001_end_to_end() -> tuple[list[dict], dict]:
    """Load the recorded DEV-001 end-to-end execution log and final report."""
    txt_path = EVAL_RESULTS_DIR / "DEV-001_end_to_end.txt"
    if txt_path.is_file():
        raw = txt_path.read_text(encoding="utf-8")
        log_marker = "--- EXECUTION LOG ---"
        rep_marker = "--- FINAL QA REPORT ---"
        if log_marker in raw and rep_marker in raw:
            log_part = raw.split(log_marker, 1)[1].split(rep_marker, 1)[0].strip()
            rep_part = raw.split(rep_marker, 1)[1].strip()
            return json.loads(log_part), json.loads(rep_part)

    # Fallback built from test_fixtures if evaluation_results file is unavailable
    a1 = json.loads((FIXTURES_DIR / "agent1_DEV-001.json").read_text(encoding="utf-8"))
    a2 = json.loads((FIXTURES_DIR / "agent2_DEV-001.json").read_text(encoding="utf-8"))
    a3 = {
        "execution_status": "SUCCESS",
        "result": {
            "label_verifications": [
                {
                    "product_id": "PRD-002",
                    "label_id": "LBL-PRD-002-V2",
                    "expected_confirmed_allergen_ids": [
                        "ALG-001", "ALG-002", "ALG-003", "ALG-004", "ALG-006"
                    ],
                    "declared_allergen_ids": [
                        "ALG-001", "ALG-002", "ALG-003", "ALG-004"
                    ],
                    "missing_allergen_ids": ["ALG-006"],
                    "unsupported_allergen_ids": [],
                    "verification_status": "MISMATCH",
                    "explanation": (
                        "Draft label LBL-PRD-002-V2 omits Tree Nuts (ALG-006, hazelnuts) "
                        "newly confirmed in ING-007 v2.0."
                    ),
                    "evidence": [
                        {
                            "source_id": "SUP-005_ING-007_v2.txt",
                            "excerpt": "Allergen statement: Contains milk, soy and hazelnuts.",
                        }
                    ],
                }
            ],
            "label_discrepancies": [
                {
                    "product_id": "PRD-002",
                    "label_id": "LBL-PRD-002-V2",
                    "discrepancy_type": "MISSING_ALLERGEN",
                    "allergen_ids": ["ALG-006"],
                    "explanation": (
                        "Draft label LBL-PRD-002-V2 omits Tree Nuts (ALG-006, hazelnuts)."
                    ),
                    "priority": "HIGH",
                    "evidence": [
                        {
                            "source_id": "SUP-005_ING-007_v2.txt",
                            "excerpt": "Allergen statement: Contains milk, soy and hazelnuts.",
                        }
                    ],
                }
            ],
            "agent_finding_verifications": [],
            "additional_findings": [],
            "recheck_requests": [],
            "recommended_actions": [
                "Update draft label LBL-PRD-002-V2 to declare Tree Nuts (hazelnuts).",
                "Verify cleaning controls for Tree Nuts on LINE-001.",
            ],
            "missing_evidence": [],
            "uncertainties": [],
            "overall_assessment": "DISCREPANCIES_FOUND",
            "summary": "Simulated fixture summary for DEV-001.",
        },
    }
    exec_log = [
        {"node": "evidence_processor", "status": "SUCCESS"},
        {"node": "agent1", "status": "SUCCESS"},
        {"node": "agent2", "status": "SUCCESS"},
        {"node": "agent3", "status": "SUCCESS"},
    ]
    report = {
        "case_id": "DEV-001",
        "trigger_type": "supplier_change",
        "workflow_status": "COMPLETED",
        "verification_status": "VERIFICATION_COMPLETED",
        "findings_status": "VERIFIED_BY_AI",
        "overall_assessment": "DISCREPANCIES_FOUND",
        "label_verifications": a3["result"]["label_verifications"],
        "label_discrepancies": a3["result"]["label_discrepancies"],
        "recommended_actions": a3["result"]["recommended_actions"],
        "missing_evidence": [],
        "uncertainties": [],
        "recheck_count": 0,
        "unresolved_recheck_requests": [],
        "agent1_output": a1,
        "agent2_output": a2,
        "agent3_output": a3,
        "review_status": "HUMAN_REVIEW_REQUIRED",
        "production_release_authorized": False,
    }
    return exec_log, report


def get_default_dev001_case() -> dict:
    """Return the canonical DEV-001 case payload."""
    return {
        "case_id": "DEV-001",
        "trigger_type": "supplier_change",
        "product_id": "PRD-002",
        "ingredient_id": "ING-007",
        "old_specification": "SUP-005_ING-007_v1.txt",
        "new_specification": "SUP-005_ING-007_v2.txt",
        "draft_labels": {
            "PRD-002": {
                "label_id": "LBL-PRD-002-V2",
                "product_id": "PRD-002",
                "version": "2.0",
                "declared_allergen_ids": ["ALG-001", "ALG-002", "ALG-003", "ALG-004"],
                "display_text": "Wheat, Milk, Egg, Soy",
                "status": "SIMULATED_DRAFT",
            }
        },
    }


def run_simulated_assessment(
    case: dict | None = None,
    scenario_variant: str = "DEV-001",
) -> dict:
    """Build a complete WorkflowState-compatible simulated assessment result."""
    base_case = deepcopy(case) if case else get_default_dev001_case()
    is_custom_case = (
        base_case.get("case_id") != "DEV-001"
        or bool(base_case.get("uploaded_documents"))
    )

    # Use DEV-001 evidence for fixture alignment when custom files are uploaded
    evidence_case = (
        get_default_dev001_case()
        if is_custom_case and not base_case.get("ingredient_id")
        else base_case
    )
    try:
        evidence = build_evidence(evidence_case)
    except Exception:
        evidence = build_evidence(get_default_dev001_case())
    source_index = build_source_index(evidence)

    exec_log, report = _load_dev001_end_to_end()
    report = deepcopy(report)
    exec_log = deepcopy(exec_log)

    # Preserve the user's case_id & trigger_type on display metadata while flagging fixture provenance
    report["case_id"] = base_case.get("case_id", report.get("case_id", "DEV-001"))
    report["trigger_type"] = base_case.get(
        "trigger_type", report.get("trigger_type", "supplier_change")
    )

    if scenario_variant == "RECHECK_CYCLE":
        recheck_req = {
            "target_agent": "AGENT_2",
            "reason": "Shared-line cleaning adequacy requires targeted re-evaluation for Tree Nuts.",
            "instructions": "Re-verify CLN-001 and CLN-002 against ALG-006 on LINE-001.",
            "relevant_source_ids": ["CLN-001", "CLN-002"],
        }
        exec_log = [
            {"node": "evidence_processor", "status": "SUCCESS"},
            {"node": "agent1", "status": "SUCCESS"},
            {"node": "agent2", "status": "SUCCESS"},
            {"node": "agent3", "status": "SUCCESS"},
            {
                "node": "prepare_recheck",
                "status": "SUCCESS",
                "target": "AGENT_2",
                "requested_agents": ["AGENT_2"],
                "requests": [recheck_req],
            },
            {"node": "agent2", "status": "SUCCESS"},
            {"node": "agent3", "status": "SUCCESS"},
        ]
        report["recheck_count"] = 1
        report["unresolved_recheck_requests"] = []
        if report.get("agent3_output", {}).get("result"):
            report["agent3_output"]["result"]["recheck_requests"] = []

    elif scenario_variant == "AGENT_FAILED":
        exec_log = [
            {"node": "evidence_processor", "status": "SUCCESS"},
            {"node": "agent1", "status": "SUCCESS"},
            {"node": "agent2", "status": "FAILED"},
        ]
        report["workflow_status"] = "FAILED"
        report["verification_status"] = "FINAL_VERIFICATION_INCOMPLETE"
        report["findings_status"] = "UNAVAILABLE"
        report["overall_assessment"] = "INSUFFICIENT_EVIDENCE"
        report["agent2_output"] = {
            "execution_status": "FAILED",
            "error": "Simulated Agent 2 failure: unable to complete production cross-contact analysis.",
            "result": None,
        }
        report["agent3_output"] = None
        report["label_verifications"] = []
        report["label_discrepancies"] = []
        report["errors"] = [
            "Simulated Agent 2 failure: unable to complete production cross-contact analysis."
        ]

    elif scenario_variant == "EMPTY_FINDINGS":
        exec_log = [
            {"node": "evidence_processor", "status": "SUCCESS"},
            {"node": "agent1", "status": "SUCCESS"},
            {"node": "agent2", "status": "SUCCESS"},
            {"node": "agent3", "status": "SUCCESS"},
        ]
        report["workflow_status"] = "COMPLETED"
        report["verification_status"] = "VERIFICATION_COMPLETED"
        report["findings_status"] = "VERIFIED_BY_AI"
        report["overall_assessment"] = "NO_DISCREPANCIES_DETECTED"
        report["label_discrepancies"] = []
        report["label_verifications"] = []
        report["recommended_actions"] = []
        report["missing_evidence"] = []
        report["uncertainties"] = []
        if report.get("agent1_output", {}).get("result"):
            report["agent1_output"]["result"]["affected_products"] = []
            report["agent1_output"]["result"]["summary"] = "No affected products or new allergens detected."
        if report.get("agent2_output", {}).get("result"):
            report["agent2_output"]["result"]["cross_contact_risks"] = []
            report["agent2_output"]["result"]["production_line_impacts"] = []
            report["agent2_output"]["result"]["summary"] = "No cross-contact risks detected."
        if report.get("agent3_output", {}).get("result"):
            report["agent3_output"]["result"]["label_discrepancies"] = []
            report["agent3_output"]["result"]["label_verifications"] = []
            report["agent3_output"]["result"]["overall_assessment"] = "NO_DISCREPANCIES_DETECTED"
            report["agent3_output"]["result"]["summary"] = "No label discrepancies detected in this simulated scenario."

    # Run Abhisheka's real evidence validation against source_index where outputs exist
    validation_reports = {}
    for key, label in [
        ("agent1_output", "AGENT_1"),
        ("agent2_output", "AGENT_2"),
        ("agent3_output", "AGENT_3"),
    ]:
        out = report.get(key)
        if out and isinstance(out, dict):
            validation_reports[label] = validate_agent_output(out, source_index)
        else:
            validation_reports[label] = {
                "status": "NOT_VALIDATED",
                "reference_validation": {},
                "coverage_validation": {},
                "review_status": "HUMAN_REVIEW_REQUIRED",
            }

    unresolved_issues = [
        {"agent": agent, "status": v.get("status"), "details": v}
        for agent, v in validation_reports.items()
        if v.get("status") != "CHECKS_PASSED"
    ]
    report["validation_reports"] = validation_reports
    report["unresolved_validation_issues"] = unresolved_issues
    report["registered_source_count"] = len(source_index)
    report["execution_log"] = exec_log
    report["review_status"] = "HUMAN_REVIEW_REQUIRED"
    report["production_release_authorized"] = False
    if report["workflow_status"] == "COMPLETED":
        report.setdefault("verification_status", "VERIFICATION_COMPLETED")
        report.setdefault("findings_status", "VERIFIED_BY_AI")

    if report["workflow_status"] == "FAILED":
        report["evidence_validation_status"] = "VALIDATION_INCOMPLETE"
    elif unresolved_issues:
        report["evidence_validation_status"] = "REVIEW_REQUIRED"
    else:
        report["evidence_validation_status"] = "CHECKS_PASSED"

    return {
        "mode": "SIMULATED",
        "is_fixture_result": True,
        "fixture_source": "DEV-001 recorded fixture" if scenario_variant == "DEV-001" else f"Simulated scenario: {scenario_variant}",
        "custom_inputs_not_analyzed": is_custom_case,
        "case": base_case,
        "evidence": evidence,
        "source_index": source_index,
        "execution_log": exec_log,
        "final_report": report,
        "workflow_status": report["workflow_status"],
        "review_status": "HUMAN_REVIEW_REQUIRED",
    }
