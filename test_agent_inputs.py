
import json
import unittest

from copy import deepcopy
from unittest.mock import patch

from agents.ingredient_recipe_agent import (
    run_ingredient_recipe_agent
)

from agents.production_risk_agent import (
    run_production_risk_agent
)

from agents.compliance_verifier_agent import (
    run_compliance_verifier_agent
)

from baseline.single_agent import run_single_agent


class TestAgentInputs(unittest.TestCase):

    def setUp(self):

        self.evidence = {
            "case": {
                "case_id": "INPUT-TEST-001",
                "trigger_type": "supplier_change",
                "ingredient_id": "ING-007"
            },
            "ingredients": [
                {"ingredient_id": "ING-007"}
            ],
            "suppliers": [
                {"supplier_id": "SUP-005"}
            ],
            "allergen_reference": [
                {"allergen_id": "ALG-006"}
            ],
            "recipes": [
                {
                    "recipe_id": "RCP-002",
                    "product_id": "PRD-002"
                }
            ],
            "proposed_recipes": [],
            "products": [
                {"product_id": "PRD-002"}
            ],
            "shared_line_products": [
                {"product_id": "PRD-001"}
            ],
            "shared_line_recipes": [
                {
                    "recipe_id": "RCP-001",
                    "product_id": "PRD-001"
                }
            ],
            "production_lines": [
                {"production_line_id": "LINE-001"}
            ],
            "cleaning_records": [
                {"cleaning_record_id": "CLN-001"}
            ],
            "specifications": [
                {
                    "document_id": "source.txt",
                    "role": "source_language",
                    "text": "Contains milk and soy."
                },
                {
                    "document_id": "translated.txt",
                    "role": "translated",
                    "text": "Contains milk."
                },
                {
                    "document_id": "substitute.txt",
                    "role": "substitute_specification",
                    "text": "Synthetic specification."
                }
            ],
            "substitution_rules": [],
            "labels": [],
            "missing_evidence": [],
            "review_status": "HUMAN_REVIEW_REQUIRED"
        }

        self.agent1_output = {
            "execution_status": "SUCCESS",
            "result": {
                "summary": "Mock ingredient findings"
            }
        }

        self.agent2_output = {
            "execution_status": "SUCCESS",
            "result": {
                "summary": "Mock production findings"
            }
        }

    # ------------------------------------
    # CAPTURE INPUT WITHOUT CALLING GEMINI
    # ------------------------------------

    def capture_input(
        self,
        module,
        function,
        *args,
        **kwargs
    ):

        with patch(
            f"{module}.ChatGoogleGenerativeAI"
        ) as mock_model:

            mock_invoke = (
                mock_model.return_value
                .with_structured_output.return_value
                .invoke
            )

            # Stop after capturing the request.
            # No real API call is made.

            mock_invoke.return_value = None

            function(*args, **kwargs)

            mock_invoke.assert_called_once()

            messages = mock_invoke.call_args.args[0]

            human_message = next(
                content
                for role, content in messages
                if role == "human"
            )

            return json.loads(human_message)

    # ------------------------------------
    # AGENT 1
    # ------------------------------------

    def test_agent1_document_roles(self):

        payload = self.capture_input(
            "agents.ingredient_recipe_agent",
            run_ingredient_recipe_agent,
            self.evidence
        )

        self.assertEqual(
            payload["specifications"],
            self.evidence["specifications"]
        )

        roles = {
            document["role"]
            for document in payload["specifications"]
        }

        self.assertEqual(
            roles,
            {
                "source_language",
                "translated",
                "substitute_specification"
            }
        )

    def test_agent1_recipe_evidence(self):

        payload = self.capture_input(
            "agents.ingredient_recipe_agent",
            run_ingredient_recipe_agent,
            self.evidence
        )

        for key in (
            "ingredients",
            "suppliers",
            "recipes",
            "proposed_recipes",
            "substitution_rules"
        ):

            self.assertEqual(
                payload[key],
                self.evidence[key]
            )

    # ------------------------------------
    # AGENT 2
    # ------------------------------------

    def test_agent2_shared_line_evidence(self):

        payload = self.capture_input(
            "agents.production_risk_agent",
            run_production_risk_agent,
            self.evidence,
            self.agent1_output
        )

        for key in (
            "shared_line_products",
            "shared_line_recipes",
            "ingredients",
            "suppliers",
            "recipes",
            "proposed_recipes",
            "specifications",
            "substitution_rules"
        ):

            self.assertEqual(
                payload[key],
                self.evidence[key]
            )

    def test_agent2_production_evidence(self):

        payload = self.capture_input(
            "agents.production_risk_agent",
            run_production_risk_agent,
            self.evidence,
            self.agent1_output
        )

        for key in (
            "production_lines",
            "cleaning_records",
            "allergen_reference",
            "products"
        ):

            self.assertEqual(
                payload[key],
                self.evidence[key]
            )

        self.assertEqual(
            payload["agent1_findings"],
            self.agent1_output["result"]
        )

    # ------------------------------------
    # AGENT 3
    # ------------------------------------

    def test_agent3_original_evidence(self):

        payload = self.capture_input(
            "agents.compliance_verifier_agent",
            run_compliance_verifier_agent,
            self.evidence,
            self.agent1_output,
            self.agent2_output
        )

        self.assertEqual(
            payload["original_evidence"],
            self.evidence
        )

        self.assertEqual(
            payload["agent1_findings"],
            self.agent1_output["result"]
        )

        self.assertEqual(
            payload["agent2_findings"],
            self.agent2_output["result"]
        )

    def test_agent3_validation_reports(self):

        reports = {
            "AGENT_1": {
                "status": "CHECKS_PASSED"
            },
            "AGENT_2": {
                "status": "ISSUES_FOUND"
            }
        }

        payload = self.capture_input(
            "agents.compliance_verifier_agent",
            run_compliance_verifier_agent,
            self.evidence,
            self.agent1_output,
            self.agent2_output,
            validation_reports=reports
        )

        self.assertEqual(
            payload["validation_reports"],
            reports
        )

    # ------------------------------------
    # SINGLE-AGENT BASELINE
    # ------------------------------------

    def test_baseline_original_evidence(self):

        payload = self.capture_input(
            "baseline.single_agent",
            run_single_agent,
            self.evidence
        )

        self.assertEqual(
            payload["original_evidence"],
            self.evidence
        )

    def test_equal_original_evidence(self):

        baseline_payload = self.capture_input(
            "baseline.single_agent",
            run_single_agent,
            self.evidence
        )

        verifier_payload = self.capture_input(
            "agents.compliance_verifier_agent",
            run_compliance_verifier_agent,
            self.evidence,
            self.agent1_output,
            self.agent2_output
        )

        self.assertEqual(
            baseline_payload["original_evidence"],
            verifier_payload["original_evidence"]
        )

    # ------------------------------------
    # RECHECKS
    # ------------------------------------

    def test_agent1_recheck_input(self):

        request = "Recheck the translated specification."

        payload = self.capture_input(
            "agents.ingredient_recipe_agent",
            run_ingredient_recipe_agent,
            self.evidence,
            recheck_request=request
        )

        self.assertEqual(
            payload["recheck_request"],
            request
        )

        self.assertEqual(
            payload["specifications"],
            self.evidence["specifications"]
        )

    def test_agent2_recheck_input(self):

        request = "Recheck shared-line allergens."

        payload = self.capture_input(
            "agents.production_risk_agent",
            run_production_risk_agent,
            self.evidence,
            self.agent1_output,
            recheck_request=request
        )

        self.assertEqual(
            payload["recheck_request"],
            request
        )

        self.assertEqual(
            payload["shared_line_recipes"],
            self.evidence["shared_line_recipes"]
        )

    def test_agent3_recheck_completed(self):

        payload = self.capture_input(
            "agents.compliance_verifier_agent",
            run_compliance_verifier_agent,
            self.evidence,
            self.agent1_output,
            self.agent2_output,
            recheck_completed=True
        )

        self.assertTrue(
            payload["recheck_completed"]
        )

        self.assertEqual(
            payload["original_evidence"],
            self.evidence
        )

    # ------------------------------------
    # ORIGINAL EVIDENCE INTEGRITY
    # ------------------------------------

    def test_original_evidence_unchanged(self):

        snapshot = deepcopy(self.evidence)

        self.capture_input(
            "agents.ingredient_recipe_agent",
            run_ingredient_recipe_agent,
            self.evidence
        )

        self.capture_input(
            "agents.production_risk_agent",
            run_production_risk_agent,
            self.evidence,
            self.agent1_output
        )

        self.capture_input(
            "agents.compliance_verifier_agent",
            run_compliance_verifier_agent,
            self.evidence,
            self.agent1_output,
            self.agent2_output
        )

        self.capture_input(
            "baseline.single_agent",
            run_single_agent,
            self.evidence
        )

        self.assertEqual(
            self.evidence,
            snapshot
        )


if __name__ == "__main__":

    unittest.main()
