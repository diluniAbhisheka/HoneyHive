import os
import unittest
from unittest.mock import patch

from frontend.services.backend_adapter import run_assessment


CASE = {
    "case_id": "DEV-001",
    "trigger_type": "supplier_change",
    "ingredient_id": "ING-007",
    "old_specification": "SUP-005_ING-007_v1.txt",
    "new_specification": "SUP-005_ING-007_v2.txt",
}


class LiveAdapterTests(unittest.TestCase):

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    @patch("workflow.graph.workflow.invoke")
    def test_live_success(self, mock_invoke):
        mock_invoke.return_value = {
            "workflow_status": "COMPLETED",
            "final_report": {
                "case_id": "DEV-001",
                "workflow_status": "COMPLETED",
                "review_status": "HUMAN_REVIEW_REQUIRED",
                "production_release_authorized": False,
            },
        }
        result = run_assessment(CASE, mode="LIVE")
        self.assertEqual(result["mode"], "LIVE")
        self.assertFalse(result["is_fixture_result"])
        self.assertIsNone(result["fixture_source"])
        self.assertFalse(result["custom_inputs_not_analyzed"])
        self.assertEqual(result["workflow_status"], "COMPLETED")
        self.assertIsNotNone(result["final_report"])
        self.assertEqual(
            result["review_status"],
            "HUMAN_REVIEW_REQUIRED",
        )
        self.assertFalse(result["production_release_authorized"])

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    @patch("workflow.graph.workflow.invoke")
    def test_live_failed_workflow(self, mock_invoke):
        mock_invoke.return_value = {
            "workflow_status": "FAILED",
            "final_report": {
                "case_id": "DEV-001",
                "workflow_status": "FAILED",
                "review_status": "HUMAN_REVIEW_REQUIRED",
                "production_release_authorized": False,
            },
        }
        result = run_assessment(CASE, mode="LIVE")
        self.assertEqual(result["workflow_status"], "FAILED")
        self.assertIsNotNone(result["final_report"])
        self.assertFalse(result["production_release_authorized"])

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    @patch("workflow.graph.workflow.invoke")
    def test_live_exception(self, mock_invoke):
        mock_invoke.side_effect = RuntimeError("Test API failure")
        result = run_assessment(CASE, mode="LIVE")
        self.assertEqual(result["workflow_status"], "FAILED")
        self.assertIsNone(result["final_report"])
        self.assertFalse(result["production_release_authorized"])
        self.assertEqual(
            result["review_status"],
            "HUMAN_REVIEW_REQUIRED",
        )

    @patch("frontend.services.backend_adapter.os.getenv")
    @patch("workflow.graph.workflow.invoke")
    def test_missing_api_key(self, mock_invoke, mock_getenv):
        mock_getenv.return_value = None
        result = run_assessment(CASE, mode="LIVE")
        self.assertEqual(result["workflow_status"], "FAILED")
        mock_invoke.assert_not_called()

    @patch("workflow.graph.workflow.invoke")
    def test_simulated_mode_preserved(self, mock_invoke):
        result = run_assessment(
            {},
            mode="SIMULATED",
            sim_scenario="DEV-001",
        )
        self.assertEqual(result["mode"], "SIMULATED")
        self.assertTrue(result["is_fixture_result"])
        mock_invoke.assert_not_called()

    def test_unsupported_mode(self):
        result = run_assessment(CASE, mode="INVALID")
        self.assertEqual(result["workflow_status"], "FAILED")


if __name__ == "__main__":
    unittest.main()
