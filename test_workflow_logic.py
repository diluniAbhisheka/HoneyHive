
import unittest
import json

from copy import deepcopy
from unittest.mock import patch

from workflow.graph import workflow


# ------------------------------------
# CONTROLLED TEST DATA
# ------------------------------------

CASE = {
    "case_id": "LOGIC-TEST-001",
    "trigger_type": "supplier_change"
}


MOCK_EVIDENCE = {
    "case": CASE,
    "missing_evidence": []
}


MOCK_AGENT1 = {
    "execution_status": "SUCCESS",
    "result": {
        "affected_products": [],
        "summary": "Simulated Agent 1 response."
    }
}


MOCK_AGENT2 = {
    "execution_status": "SUCCESS",
    "result": {
        "cross_contact_risks": [],
        "summary": "Simulated Agent 2 response."
    }
}


# ------------------------------------
# HELPER FUNCTIONS
# ------------------------------------

def make_recheck_request(target):

    return {
        "target_agent": target,
        "reason": f"Controlled test for {target}",
        "instructions": f"Reassess findings for {target}",
        "relevant_source_ids": [
            "TEST-DOCUMENT"
        ]
    }


def make_verifier_output(targets=None):

    targets = targets or []

    return {
        "execution_status": "SUCCESS",

        "result": {
            "overall_assessment":
                "DISCREPANCIES_FOUND",

            "label_verifications": [],

            "label_discrepancies": [
                {
                    "product_id": "PRD-002",
                    "discrepancy_type":
                        "MISSING_ALLERGEN",
                    "allergen_ids": ["ALG-006"]
                }
            ],

            "recommended_actions": [
                "Conduct human QA review."
            ],

            "missing_evidence": [],

            "uncertainties": [],

            "recheck_requests": [
                make_recheck_request(target)
                for target in targets
            ],

            "summary":
                "Controlled verifier response.",

            "review_status":
                "HUMAN_REVIEW_REQUIRED"
        }
    }


def make_failed_verifier():

    return {
        "execution_status": "FAILED",

        "agent_name":
            "Independent Compliance Verifier",

        "error":
            "Simulated API 503 failure",

        "review_status":
            "HUMAN_REVIEW_REQUIRED"
    }


# ------------------------------------
# WORKFLOW TEST CLASS
# ------------------------------------

class TestWorkflowLogic(unittest.TestCase):

    def execute_workflow(self, verifier_outputs):

        with patch(
            "workflow.nodes.build_evidence",
            return_value=deepcopy(MOCK_EVIDENCE)
        ), patch(
            "workflow.nodes.run_ingredient_recipe_agent",
            return_value=deepcopy(MOCK_AGENT1)
        ) as agent1, patch(
            "workflow.nodes.run_production_risk_agent",
            return_value=deepcopy(MOCK_AGENT2)
        ) as agent2, patch(
            "workflow.nodes.run_compliance_verifier_agent",
            side_effect=deepcopy(verifier_outputs)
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
    # TEST 1: NORMAL EXECUTION
    # --------------------------------

    def test_normal_execution(self):

        result, a1, a2, a3 = self.execute_workflow([
            make_verifier_output()
        ])

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(report["recheck_count"], 0)

        self.assertEqual(a1.call_count, 1)
        self.assertEqual(a2.call_count, 1)
        self.assertEqual(a3.call_count, 1)

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 2: AGENT 1 RECHECK
    # --------------------------------

    def test_agent1_recheck(self):

        result, a1, a2, a3 = self.execute_workflow([
            make_verifier_output(["AGENT_1"]),
            make_verifier_output()
        ])

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(report["recheck_count"], 1)

        self.assertEqual(a1.call_count, 2)
        self.assertEqual(a2.call_count, 2)
        self.assertEqual(a3.call_count, 2)

        instruction = a1.call_args.kwargs.get(
            "recheck_request"
        )

        self.assertIsNotNone(instruction)

        self.assertEqual(
            json.loads(instruction)[0]["target_agent"],
            "AGENT_1"
        )

        self.assertIsNone(
            a2.call_args.kwargs.get("recheck_request")
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 3: AGENT 2 RECHECK
    # --------------------------------

    def test_agent2_recheck(self):

        result, a1, a2, a3 = self.execute_workflow([
            make_verifier_output(["AGENT_2"]),
            make_verifier_output()
        ])

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(report["recheck_count"], 1)

        self.assertEqual(a1.call_count, 1)
        self.assertEqual(a2.call_count, 2)
        self.assertEqual(a3.call_count, 2)

        instruction = a2.call_args.kwargs.get(
            "recheck_request"
        )

        self.assertIsNotNone(instruction)

        self.assertEqual(
            json.loads(instruction)[0]["target_agent"],
            "AGENT_2"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 4: BOTH AGENTS RECHECK
    # --------------------------------

    def test_both_agents_recheck(self):

        result, a1, a2, a3 = self.execute_workflow([
            make_verifier_output([
                "AGENT_1",
                "AGENT_2"
            ]),
            make_verifier_output()
        ])

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(report["recheck_count"], 1)

        self.assertEqual(a1.call_count, 2)
        self.assertEqual(a2.call_count, 2)
        self.assertEqual(a3.call_count, 2)

        instruction1 = a1.call_args.kwargs.get(
            "recheck_request"
        )

        instruction2 = a2.call_args.kwargs.get(
            "recheck_request"
        )

        self.assertIsNotNone(instruction1)
        self.assertIsNotNone(instruction2)

        self.assertEqual(
            json.loads(instruction1)[0]["target_agent"],
            "AGENT_1"
        )

        self.assertEqual(
            json.loads(instruction2)[0]["target_agent"],
            "AGENT_2"
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 5: MAXIMUM RECHECK LIMIT
    # --------------------------------

    def test_maximum_recheck_limit(self):

        result, a1, a2, a3 = self.execute_workflow([
            make_verifier_output(["AGENT_1"]),
            make_verifier_output(["AGENT_1"])
        ])

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "COMPLETED"
        )

        self.assertEqual(report["recheck_count"], 1)

        self.assertEqual(a1.call_count, 2)
        self.assertEqual(a2.call_count, 2)
        self.assertEqual(a3.call_count, 2)

        self.assertEqual(
            len(report["unresolved_recheck_requests"]),
            1
        )

        self.assertEqual(
            report["unresolved_recheck_requests"][0],
            make_recheck_request("AGENT_1")
        )

        self.assertTrue(
            a3.call_args.kwargs.get(
                "recheck_completed"
            )
        )

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 6: INITIAL VERIFIER FAILURE
    # --------------------------------

    def test_initial_verifier_failure(self):

        result, a1, a2, a3 = self.execute_workflow([
            make_failed_verifier()
        ])

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "FAILED"
        )

        self.assertEqual(
            report["verification_status"],
            "FINAL_VERIFICATION_INCOMPLETE"
        )

        self.assertFalse(
            report["using_previous_verification"]
        )

        self.assertEqual(
            report["findings_status"],
            "UNAVAILABLE"
        )

        self.assertEqual(
            report["overall_assessment"],
            "INSUFFICIENT_EVIDENCE"
        )

        self.assertEqual(report["recheck_count"], 0)

        self.assertEqual(a3.call_count, 1)

        self.assert_safe_report(report)


    # --------------------------------
    # TEST 7: FINAL VERIFIER FAILURE
    # --------------------------------

    def test_final_verifier_failure(self):

        result, a1, a2, a3 = self.execute_workflow([
            make_verifier_output([
                "AGENT_1",
                "AGENT_2"
            ]),
            make_failed_verifier()
        ])

        report = result["final_report"]

        self.assertEqual(
            report["workflow_status"],
            "FAILED"
        )

        self.assertEqual(
            report["verification_status"],
            "FINAL_VERIFICATION_INCOMPLETE"
        )

        self.assertTrue(
            report["using_previous_verification"]
        )

        self.assertIsNotNone(
            report["previous_verifier_output"]
        )

        self.assertEqual(
            report["findings_status"],
            "PRELIMINARY_REQUIRES_REVERIFICATION"
        )

        self.assertEqual(
            report["overall_assessment"],
            "INSUFFICIENT_EVIDENCE"
        )

        self.assertEqual(report["recheck_count"], 1)

        self.assertEqual(
            report["label_discrepancies"],
            make_verifier_output()["result"][
                "label_discrepancies"
            ]
        )

        self.assertEqual(
            len(report["unresolved_recheck_requests"]),
            2
        )

        self.assertEqual(a1.call_count, 2)
        self.assertEqual(a2.call_count, 2)
        self.assertEqual(a3.call_count, 2)

        self.assert_safe_report(report)


if __name__ == "__main__":

    unittest.main(verbosity=2)
