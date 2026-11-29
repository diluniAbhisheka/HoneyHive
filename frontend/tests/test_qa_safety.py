"""Regression tests for QA findings and audit exports."""

import csv
import io
import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from frontend.views.qa_review import (
    _build_export_record,
    _record_to_csv,
)

from frontend.services.mock_service import (
    get_default_dev001_case,
    run_simulated_assessment,
)


APP_PATH = str(
    Path(__file__).resolve().parents[1] / "app.py"
)


QA_STATE = {
    "reviewer_name": "Demo QA Reviewer",
    "decision": "Corrections requested",
    "comments": "Validate cleaning effectiveness.",
    "timestamp": "2026-11-27 00:00:00 UTC",
}


def make_report():

    return {
        "case_id": "TEST-QA-001",
        "trigger_type": "supplier_change",
        "workflow_status": "COMPLETED",
        "overall_assessment": "DISCREPANCIES_FOUND",
        "verification_status": "VERIFICATION_COMPLETED",
        "evidence_validation_status": "REVIEW_REQUIRED",

        "label_discrepancies": [
            {
                "product_id": "PRD-002",
                "allergen_ids": ["ALG-006"],
            }
        ],

        "missing_evidence": [
            "Hazelnut cleaning validation unavailable."
        ],

        "uncertainties": [
            "Cleaning effectiveness remains uncertain."
        ],

        "unresolved_validation_issues": [
            {
                "agent": "AGENT_2",
                "status": "ISSUES_FOUND",
            }
        ],

        "unresolved_recheck_requests": [
            {
                "target_agent": "AGENT_2",
                "reason": "Review original cleaning records.",
            }
        ],

        "recommended_actions": [
            "Validate cleaning effectiveness."
        ],

        "recheck_count": 1,

        "agent2_output": {
            "result": {
                "cross_contact_risks": [
                    {
                        "allergen_id": "ALG-006",
                        "potentially_affected_product_id":
                            "PRD-001",
                    }
                ],
                "cleaning_assessments": [
                    {
                        "cleaning_record_id": "CLN-001",
                        "evidence_adequacy": "INADEQUATE",
                    }
                ],
            }
        },
    }


# TEST 1
def test_export_preserves_uncertainties():

    report = make_report()

    record = _build_export_record(
        report,
        QA_STATE,
    )

    assert record["uncertainties"] == report["uncertainties"]

    assert record["missing_evidence"] == (
        report["missing_evidence"]
    )


# TEST 2
def test_export_preserves_unresolved_issues():

    report = make_report()

    record = _build_export_record(
        report,
        QA_STATE,
    )

    assert record["unresolved_validation_issues"] == (
        report["unresolved_validation_issues"]
    )

    assert record["unresolved_recheck_requests"] == (
        report["unresolved_recheck_requests"]
    )

    assert record["recheck_count"] == 1


# TEST 3
def test_export_preserves_production_findings():

    report = make_report()

    record = _build_export_record(
        report,
        QA_STATE,
    )

    assert len(record["label_discrepancies"]) == 1
    assert len(record["cross_contact_risks"]) == 1
    assert len(record["cleaning_assessments"]) == 1

    assert record["production_release_authorized"] is False

    assert record["review_status"] == (
        "HUMAN_REVIEW_REQUIRED"
    )


# TEST 4
def test_csv_preserves_nested_findings():

    record = _build_export_record(
        make_report(),
        QA_STATE,
    )

    csv_text = _record_to_csv(record)

    parsed = next(
        csv.DictReader(io.StringIO(csv_text))
    )

    assert json.loads(
        parsed["cross_contact_risks"]
    ) == record["cross_contact_risks"]

    assert json.loads(
        parsed["unresolved_recheck_requests"]
    ) == record["unresolved_recheck_requests"]

    assert json.loads(
        parsed["uncertainties"]
    ) == record["uncertainties"]


# TEST 5
def test_csv_neutralizes_formula_like_input():

    csv_text = _record_to_csv({
        "reviewer_name": "=1+1",
        "comments": "@SUM(A1:A2)",
    })

    parsed = next(
        csv.DictReader(io.StringIO(csv_text))
    )

    assert parsed["reviewer_name"] == "'=1+1"
    assert parsed["comments"] == "'@SUM(A1:A2)"


# TEST 6
def test_export_handles_missing_optional_fields():

    record = _build_export_record(
        {"case_id": "EMPTY-REPORT"},
        {},
    )

    assert record["uncertainties"] == []
    assert record["missing_evidence"] == []
    assert record["cross_contact_risks"] == []
    assert record["cleaning_assessments"] == []
    assert record["unresolved_validation_issues"] == []
    assert record["unresolved_recheck_requests"] == []

    assert record["production_release_authorized"] is False


# TEST 7
def test_qa_page_displays_unresolved_findings():

    at = AppTest.from_file(
        APP_PATH,
        default_timeout=30,
    ).run()

    case = get_default_dev001_case()

    result = run_simulated_assessment(
        case,
        scenario_variant="DEV-001",
    )

    result["final_report"].update({
        "uncertainties": [
            "Cleaning effectiveness remains uncertain."
        ],
        "unresolved_validation_issues": [
            {
                "agent": "AGENT_2",
                "status": "ISSUES_FOUND",
            }
        ],
        "unresolved_recheck_requests": [
            {
                "target_agent": "AGENT_2",
                "reason": "Review original cleaning records.",
            }
        ],
    })

    at.session_state["assessment_result"] = result
    at.session_state["active_assessment"] = case

    at.button(
        key="nav_Human QA Review"
    ).click().run()

    assert not at.exception

    warnings = [
        item.value for item in at.warning
    ]

    assert any(
        "Cleaning effectiveness remains uncertain"
        in message
        for message in warnings
    )

    assert any(
        "ISSUES_FOUND" in message
        for message in warnings
    )

    assert any(
        "Review original cleaning records"
        in message
        for message in warnings
    )

    assert any(
        "does not authorize production release"
        in message
        for message in warnings
    )
