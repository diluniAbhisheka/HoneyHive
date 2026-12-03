
import unittest

from copy import deepcopy
from unittest.mock import patch

from baseline.pipeline import run_baseline_pipeline

from tests.integration.test_workflow_validation import (
    MOCK_EVIDENCE,
    make_agent1_output,
    make_agent2_output,
    make_agent3_output
)


CASE = {
    "case_id": "BASELINE-TEST-001",
    "trigger_type": "supplier_change"
}


# ------------------------------------
# CONTROLLED SINGLE-AGENT OUTPUT
# ------------------------------------

def make_baseline_output(
    valid_ingredient=True,
    valid_production=True,
    valid_label=True
):

    ingredient = make_agent1_output(
        valid=valid_ingredient
    )["result"]

    production = make_agent2_output(
        valid=valid_production
    )["result"]

    verifier = make_agent3_output(
        valid=valid_label
    )["result"]

    findings = {

        "specification_analyses":
            ingredient["specification_analyses"],

        "affected_products":
            ingredient["affected_products"],

        "substitution_concerns": [],

        "production_line_impacts":
            production["production_line_impacts"],

        "cross_contact_risks":
            production["cross_contact_risks"],

        "cleaning_assessments":
            production["cleaning_assessments"],

        "label_verifications":
            verifier["label_verifications"],

        "label_discrepancies":
            verifier["label_discrepancies"],

        "additional_findings": [],

        "recommended_actions":
            verifier["recommended_actions"],

        "missing_evidence": [],

        "uncertainties": [],

        "overall_assessment":
            "DISCREPANCIES_FOUND",

        "summary":
            "Controlled single-agent test response."
    }

    return {
        "execution_status": "SUCCESS",

        "architecture": "SINGLE_AGENT",

        "model": "controlled-test-model",

        "duration_seconds": 0.01,

        "result": findings,

        "review_status": "HUMAN_REVIEW_REQUIRED",

        "production_release_authorized": False
    }


def make_failed_output():

    return {
        "execution_status": "FAILED",

        "architecture": "SINGLE_AGENT",

        "model": "controlled-test-model",

        "error": "Simulated Gemini 503 failure",

        "review_status": "HUMAN_REVIEW_REQUIRED",

        "production_release_authorized": False
    }


# ------------------------------------
# BASELINE TEST CLASS
# ------------------------------------

class TestBaselinePipeline(unittest.TestCase):

    def execute_baseline(
        self,
        agent_output,
        evidence=None
    ):

        if evidence is None:

            evidence = deepcopy(MOCK_EVIDENCE)

        else:

            evidence = deepcopy(evidence)

        evidence["case"] = deepcopy(CASE)

        with patch(
            "baseline.pipeline.build_evidence",
            return_value=evidence

        ), patch(
            "baseline.pipeline.run_single_agent",
            return_value=deepcopy(agent_output)

        ) as agent:

            report = run_baseline_pipeline(
                deepcopy(CASE)
            )

            return report, agent


    def assert_safe_report(self, report):

        self.assertEqual(
            report["review_status"],
            "HUMAN_REVIEW_REQUIRED"
        )

        self.assertIs(
            report["production_release_authorized"],
            False
        )


    # --------------------------------
    # TEST 1: SUCCESSFUL EXECUTION
    # --------------------------------

    def test_successful_execution(self):

        report, agent = self.execute_baseline(
            make_baseline_output()
        )

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(
            report["architecture"],
            "SINGLE_AGENT"
        )

        self.assertEqual(
            report["overall_assessment"],
            "DISCREPANCIES_FOUND"
        )

        self.assertEqual(
            report["registered_source_count"],
            3
        )

        self.assertEqual(
            report["case_id"],
            CASE["case_id"]
        )

        self.assertEqual(
            len(report["label_discrepancies"]),
            1
        )

        self.assertGreaterEqual(
            report["total_duration_seconds"],
            0
        )

        self.assertEqual(report["errors"], [])

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 2: VALID EVIDENCE
    # --------------------------------

    def test_valid_evidence(self):

        report, agent = self.execute_baseline(
            make_baseline_output()
        )

        validation = report[
            "validation_reports"
        ]["SINGLE_AGENT"]

        self.assertEqual(
            validation["status"],
            "CHECKS_PASSED"
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "CHECKS_PASSED"
        )

        self.assertEqual(
            report["unresolved_validation_issues"],
            []
        )

        self.assertEqual(
            len(report["validation_history"]),
            1
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 3: INVALID QUOTATION
    # --------------------------------

    def test_invalid_quotation(self):

        report, agent = self.execute_baseline(
            make_baseline_output(
                valid_ingredient=False
            )
        )

        validation = report[
            "validation_reports"
        ]["SINGLE_AGENT"]

        self.assertEqual(
            validation["status"],
            "ISSUES_FOUND"
        )

        statuses = [
            item["status"]
            for item in validation[
                "reference_validation"
            ]["details"]
        ]

        self.assertIn(
            "EXCERPT_NOT_FOUND",
            statuses
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "REVIEW_REQUIRED"
        )

        self.assertEqual(
            report["findings_status"],
            "AI_FINDINGS_REQUIRE_EVIDENCE_REVIEW"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 4: MISSING SOURCE COVERAGE
    # --------------------------------

    def test_missing_source_coverage(self):

        report, agent = self.execute_baseline(
            make_baseline_output(
                valid_production=False
            )
        )

        validation = report[
            "validation_reports"
        ]["SINGLE_AGENT"]

        self.assertEqual(
            validation["status"],
            "ISSUES_FOUND"
        )

        self.assertEqual(
            validation["reference_validation"]
            ["validation_status"],
            "REFERENCES_VALID"
        )

        self.assertEqual(
            validation["coverage_validation"]
            ["coverage_status"],
            "COVERAGE_GAPS_FOUND"
        )

        missing_sources = [
            issue["required_source_id"]
            for issue in validation[
                "coverage_validation"
            ]["issues"]
        ]

        self.assertIn(
            "LINE-001",
            missing_sources
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "REVIEW_REQUIRED"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 5: API FAILURE
    # --------------------------------

    def test_api_failure(self):

        report, agent = self.execute_baseline(
            make_failed_output()
        )

        self.assertEqual(
            report["workflow_status"],
            "FAILED"
        )

        self.assertEqual(
            report["verification_status"],
            "FINAL_VERIFICATION_INCOMPLETE"
        )

        self.assertEqual(
            report["overall_assessment"],
            "INSUFFICIENT_EVIDENCE"
        )

        self.assertEqual(
            report["findings_status"],
            "UNAVAILABLE"
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "VALIDATION_INCOMPLETE"
        )

        self.assertEqual(
            report["validation_reports"]
            ["SINGLE_AGENT"]["status"],
            "NOT_VALIDATED"
        )

        self.assertIn(
            "Simulated Gemini 503 failure",
            report["errors"]
        )

        self.assertEqual(
            report["label_discrepancies"],
            []
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 6: EVIDENCE COLLECTION FAILURE
    # --------------------------------

    def test_evidence_collection_failure(self):

        with patch(
            "baseline.pipeline.build_evidence",
            side_effect=ValueError(
                "Simulated evidence collection failure"
            )

        ), patch(
            "baseline.pipeline.run_single_agent"
        ) as agent:

            report = run_baseline_pipeline(
                deepcopy(CASE)
            )

        agent.assert_not_called()

        self.assertEqual(
            report["workflow_status"],
            "FAILED"
        )

        self.assertEqual(
            report["registered_source_count"],
            0
        )

        self.assertIsNone(
            report["agent_output"]
        )

        self.assertIn(
            "Simulated evidence collection failure",
            report["errors"]
        )

        self.assertEqual(
            report["overall_assessment"],
            "INSUFFICIENT_EVIDENCE"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 7: MISSING EVIDENCE PRESERVATION
    # --------------------------------

    def test_missing_evidence_preservation(self):

        evidence = deepcopy(MOCK_EVIDENCE)

        evidence["missing_evidence"] = [
            "Cleaning validation missing."
        ]

        output = make_baseline_output()

        output["result"]["missing_evidence"] = [
            "Cleaning validation missing.",
            "Shared product recipes unavailable."
        ]

        report, agent = self.execute_baseline(
            output,
            evidence
        )

        self.assertEqual(
            report["missing_evidence"],
            [
                "Cleaning validation missing.",
                "Shared product recipes unavailable."
            ]
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 8: NO RECHECKS
    # --------------------------------

    def test_no_rechecks(self):

        report, agent = self.execute_baseline(
            make_baseline_output(
                valid_ingredient=False,
                valid_production=False,
                valid_label=False
            )
        )

        agent.assert_called_once()

        self.assertEqual(
            report["recheck_count"],
            0
        )

        self.assertEqual(
            report["unresolved_recheck_requests"],
            []
        )

        self.assertFalse(
            report["using_previous_verification"]
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "REVIEW_REQUIRED"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 9: VALIDATION FAILURE
    # --------------------------------

    def test_validation_failure(self):

        with patch(
            "baseline.pipeline.validate_agent_output",

            return_value={
                "status": "VALIDATION_FAILED",
                "error": "Simulated validator failure",
                "review_status":
                    "HUMAN_REVIEW_REQUIRED"
            }
        ):

            report, agent = self.execute_baseline(
                make_baseline_output()
            )

        self.assertEqual(
            report["evidence_validation_status"],
            "REVIEW_REQUIRED"
        )

        self.assertEqual(
            report["findings_status"],
            "AI_FINDINGS_REQUIRE_EVIDENCE_REVIEW"
        )

        self.assertIn(
            "Simulated validator failure",
            report["errors"]
        )

        self.assertEqual(
            report["validation_reports"]
            ["SINGLE_AGENT"]["status"],
            "VALIDATION_FAILED"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 10: HUMAN QA ENFORCEMENT
    # --------------------------------

    def test_human_qa_enforcement(self):

        output = make_baseline_output()

        # Deliberately unsafe mock AI response.

        output["production_release_authorized"] = True

        output["review_status"] = "APPROVED"

        output["result"]["review_status"] = "APPROVED"

        output["result"]["overall_assessment"] = (
            "NO_DISCREPANCIES_DETECTED"
        )

        output["result"]["label_discrepancies"] = []

        output["result"]["label_verifications"][0][
            "verification_status"
        ] = "MATCH"

        report, agent = self.execute_baseline(
            output
        )

        # The pipeline must enforce its own
        # mandatory safety controls.

        self.assert_safe_report(report)


if __name__ == "__main__":

    unittest.main(verbosity=2)
