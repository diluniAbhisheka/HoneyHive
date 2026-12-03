
import unittest

from copy import deepcopy
from unittest.mock import patch

from workflow.graph import workflow

from tests.integration.test_workflow_logic import (
    CASE,
    make_verifier_output,
    make_failed_verifier
)


# ------------------------------------
# CONTROLLED ORIGINAL EVIDENCE
# ------------------------------------

MOCK_EVIDENCE = {
    "case": CASE,

    "specifications": [
        {
            "document_id": "TEST-DOCUMENT",
            "role": "proposed",
            "text": "Contains milk, soy and hazelnuts."
        }
    ],

    "production_lines": [
        {
            "production_line_id": "LINE-001",
            "handled_allergen_ids": [
                "ALG-001",
                "ALG-002"
            ]
        }
    ],

    "labels": [
        {
            "product_id": "PRD-002",
            "draft": {
                "label_id": "LBL-PRD-002-V2",
                "declared_allergen_ids": [
                    "ALG-001",
                    "ALG-002"
                ]
            }
        }
    ],

    "missing_evidence": []
}


# ------------------------------------
# EVIDENCE REFERENCE HELPERS
# ------------------------------------

def text_reference(source_id, excerpt):

    return {
        "source_id": source_id,
        "excerpt": excerpt
    }


def structured_reference(
    source_id,
    field,
    value,
    operator="equals"
):

    return {
        "source_id": source_id,
        "field": field,
        "value": value,
        "operator": operator
    }


# ------------------------------------
# CONTROLLED AGENT 1 OUTPUT
# ------------------------------------

def make_agent1_output(valid=True):

    excerpt = (
        "Contains milk, soy and hazelnuts."
        if valid
        else "Contains no allergens."
    )

    return {
        "execution_status": "SUCCESS",

        "result": {
            "specification_analyses": [
                {
                    "document_id": "TEST-DOCUMENT",

                    "allergens": [
                        {
                            "allergen_id": "ALG-006",
                            "allergen_name": "Hazelnuts",

                            "evidence": [
                                text_reference(
                                    "TEST-DOCUMENT",
                                    excerpt
                                )
                            ]
                        }
                    ]
                }
            ],

            "affected_products": [],

            "summary": "Controlled Agent 1 output."
        }
    }


# ------------------------------------
# CONTROLLED AGENT 2 OUTPUT
# ------------------------------------

def make_agent2_output(valid=True):

    if valid:

        reference = structured_reference(
            "LINE-001",
            "production_line_id",
            "LINE-001"
        )

    else:

        # Genuine quotation but missing
        # the required production line reference.

        reference = text_reference(
            "TEST-DOCUMENT",
            "Contains milk, soy and hazelnuts."
        )

    return {
        "execution_status": "SUCCESS",

        "result": {
            "production_line_impacts": [
                {
                    "production_line_id": "LINE-001",

                    "evidence": [reference]
                }
            ],

            "cross_contact_risks": [],

            "cleaning_assessments": [],

            "summary": "Controlled Agent 2 output."
        }
    }


# ------------------------------------
# CONTROLLED AGENT 3 OUTPUT
# ------------------------------------

def make_agent3_output(targets=None, valid=True):

    output = make_verifier_output(targets)

    label_id = "LBL-PRD-002-V2"

    reference = structured_reference(
        label_id,
        "declared_allergen_ids",
        "ALG-002" if valid else "ALG-006",
        "contains"
    )

    output["result"]["label_verifications"] = [
        {
            "product_id": "PRD-002",
            "label_id": label_id,

            "verification_status": "MISMATCH",

            "evidence": [reference]
        }
    ]

    return output


# ------------------------------------
# TEST CLASS
# ------------------------------------

class TestWorkflowValidation(unittest.TestCase):

    def execute_workflow(
        self,
        agent1_outputs,
        agent2_outputs,
        agent3_outputs
    ):

        with patch(
            "workflow.nodes.build_evidence",
            return_value=deepcopy(MOCK_EVIDENCE)

        ), patch(
            "workflow.nodes.run_ingredient_recipe_agent",
            side_effect=deepcopy(agent1_outputs)

        ) as agent1, patch(
            "workflow.nodes.run_production_risk_agent",
            side_effect=deepcopy(agent2_outputs)

        ) as agent2, patch(
            "workflow.nodes.run_compliance_verifier_agent",
            side_effect=deepcopy(agent3_outputs)

        ) as agent3:

            result = workflow.invoke(
                {"case": deepcopy(CASE)},
                config={"recursion_limit": 25}
            )

            return result, agent1, agent2, agent3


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
    # TEST 1: VALID WORKFLOW
    # --------------------------------

    def test_valid_workflow(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output()],
            [make_agent2_output()],
            [make_agent3_output()]
        )

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(
            report["registered_source_count"],
            3
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "CHECKS_PASSED"
        )

        self.assertEqual(
            report["unresolved_validation_issues"],
            []
        )

        for agent in ["AGENT_1", "AGENT_2", "AGENT_3"]:

            self.assertEqual(
                report["validation_reports"][agent]["status"],
                "CHECKS_PASSED"
            )

        self.assertEqual(
            len(report["validation_history"]),
            3
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 2: WARNING PROPAGATION
    # --------------------------------

    def test_warning_propagation(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output(valid=False)],
            [make_agent2_output(valid=False)],
            [make_agent3_output()]
        )

        reports = a3.call_args.kwargs[
            "validation_reports"
        ]

        self.assertEqual(
            reports["AGENT_1"]["status"],
            "ISSUES_FOUND"
        )

        self.assertEqual(
            reports["AGENT_2"]["status"],
            "ISSUES_FOUND"
        )

        self.assertEqual(
            reports["AGENT_1"]
            ["reference_validation"]
            ["details"][0]["status"],
            "EXCERPT_NOT_FOUND"
        )

        self.assertEqual(
            reports["AGENT_2"]
            ["coverage_validation"]
            ["issues"][0]["required_source_id"],
            "LINE-001"
        )

        self.assert_safe_report(
            result["final_report"]
        )


    # --------------------------------
    # TEST 3: UNRESOLVED ISSUES
    # --------------------------------

    def test_unresolved_validation_issues(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output()],
            [make_agent2_output(valid=False)],
            [make_agent3_output()]
        )

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "REVIEW_REQUIRED"
        )

        self.assertEqual(
            report["findings_status"],
            "AI_FINDINGS_REQUIRE_EVIDENCE_REVIEW"
        )

        issues = report[
            "unresolved_validation_issues"
        ]

        self.assertEqual(len(issues), 1)

        self.assertEqual(
            issues[0]["agent"],
            "AGENT_2"
        )

        self.assertEqual(
            issues[0]["status"],
            "ISSUES_FOUND"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 4: RECHECK CORRECTION
    # --------------------------------

    def test_recheck_correction(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output()],

            [
                make_agent2_output(valid=False),
                make_agent2_output(valid=True)
            ],

            [
                make_agent3_output(["AGENT_2"]),
                make_agent3_output()
            ]
        )

        report = result["final_report"]

        self.assertEqual(
            report["recheck_count"],
            1
        )

        self.assertEqual(a1.call_count, 1)
        self.assertEqual(a2.call_count, 2)
        self.assertEqual(a3.call_count, 2)

        first_reports = a3.call_args_list[0].kwargs[
            "validation_reports"
        ]

        second_reports = a3.call_args_list[1].kwargs[
            "validation_reports"
        ]

        self.assertEqual(
            first_reports["AGENT_2"]["status"],
            "ISSUES_FOUND"
        )

        self.assertEqual(
            second_reports["AGENT_2"]["status"],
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

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 5: VALIDATION HISTORY
    # --------------------------------

    def test_validation_history(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output()],

            [
                make_agent2_output(valid=False),
                make_agent2_output(valid=True)
            ],

            [
                make_agent3_output(["AGENT_2"]),
                make_agent3_output()
            ]
        )

        report = result["final_report"]

        history = report["validation_history"]

        self.assertEqual(len(history), 5)

        agent2_history = [
            entry for entry in history
            if entry["agent"] == "AGENT_2"
        ]

        self.assertEqual(
            len(agent2_history),
            2
        )

        self.assertEqual(
            agent2_history[0]["recheck_count"],
            0
        )

        self.assertEqual(
            agent2_history[0]["validation"]["status"],
            "ISSUES_FOUND"
        )

        self.assertEqual(
            agent2_history[1]["recheck_count"],
            1
        )

        self.assertEqual(
            agent2_history[1]["validation"]["status"],
            "CHECKS_PASSED"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 6: VERIFIER VALIDATION
    # --------------------------------

    def test_verifier_invalid_reference(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output()],
            [make_agent2_output()],
            [make_agent3_output(valid=False)]
        )

        report = result["final_report"]

        validation = report[
            "validation_reports"
        ]["AGENT_3"]

        self.assertEqual(
            validation["status"],
            "ISSUES_FOUND"
        )

        self.assertEqual(
            validation["reference_validation"]
            ["details"][0]["status"],
            "VALUE_MISMATCH"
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
    # TEST 7: FINAL VERIFIER FAILURE
    # --------------------------------

    def test_final_verifier_validation_preserved(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output()],

            [
                make_agent2_output(valid=False),
                make_agent2_output(valid=True)
            ],

            [
                make_agent3_output(["AGENT_2"]),
                make_failed_verifier()
            ]
        )

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "FAILED"
        )

        self.assertTrue(
            report["using_previous_verification"]
        )

        self.assertEqual(
            report["findings_status"],
            "PRELIMINARY_REQUIRES_REVERIFICATION"
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "VALIDATION_INCOMPLETE"
        )

        self.assertIsNotNone(
            report["previous_verifier_validation"]
        )

        self.assertEqual(
            report["previous_verifier_validation"]["status"],
            "CHECKS_PASSED"
        )

        self.assertEqual(
            report["validation_reports"]
            ["AGENT_3"]["status"],
            "NOT_VALIDATED"
        )

        self.assertEqual(
            report["overall_assessment"],
            "INSUFFICIENT_EVIDENCE"
        )

        self.assertEqual(
            len(report["label_discrepancies"]),
            1
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 8: INITIAL VERIFIER FAILURE
    # --------------------------------

    def test_initial_verifier_validation_failure(self):

        result, a1, a2, a3 = self.execute_workflow(
            [make_agent1_output()],
            [make_agent2_output()],
            [make_failed_verifier()]
        )

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "FAILED"
        )

        self.assertFalse(
            report["using_previous_verification"]
        )

        self.assertIsNone(
            report["previous_verifier_validation"]
        )

        self.assertEqual(
            report["evidence_validation_status"],
            "VALIDATION_INCOMPLETE"
        )

        self.assertEqual(
            report["findings_status"],
            "UNAVAILABLE"
        )

        self.assertEqual(
            report["validation_reports"]
            ["AGENT_3"]["status"],
            "NOT_VALIDATED"
        )

        self.assert_safe_report(report)


if __name__ == "__main__":

    unittest.main(verbosity=2)
