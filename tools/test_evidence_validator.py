
import unittest

from tools.evidence_validator import (
    validate_reference,
    validate_agent_evidence
)


SOURCE_INDEX = {
    "SUP-005_ING-007_v2.txt":
        "Allergen statement: Contains milk, soy and hazelnuts."
}


class TestEvidenceValidator(unittest.TestCase):

    def test_valid_reference(self):

        reference = {
            "source_id": "SUP-005_ING-007_v2.txt",
            "excerpt": "Contains milk, soy and hazelnuts."
        }

        result = validate_reference(
            reference, SOURCE_INDEX
        )

        self.assertEqual(
            result["status"], "VALID"
        )


    def test_unknown_source(self):

        reference = {
            "source_id": "FAKE-DOCUMENT.txt",
            "excerpt": "Contains milk."
        }

        result = validate_reference(
            reference, SOURCE_INDEX
        )

        self.assertEqual(
            result["status"], "UNKNOWN_SOURCE"
        )


    def test_incorrect_excerpt(self):

        reference = {
            "source_id": "SUP-005_ING-007_v2.txt",
            "excerpt": "Contains milk, soy and peanuts."
        }

        result = validate_reference(
            reference, SOURCE_INDEX
        )

        self.assertEqual(
            result["status"], "EXCERPT_NOT_FOUND"
        )


    def test_empty_excerpt(self):

        reference = {
            "source_id": "SUP-005_ING-007_v2.txt",
            "excerpt": ""
        }

        result = validate_reference(
            reference, SOURCE_INDEX
        )

        self.assertEqual(
            result["status"], "EMPTY_EXCERPT"
        )


    def test_missing_source_id(self):

        reference = {
            "excerpt": "Contains milk."
        }

        result = validate_reference(
            reference, SOURCE_INDEX
        )

        self.assertEqual(
            result["status"], "MISSING_SOURCE_ID"
        )


    def test_text_normalization(self):

        reference = {
            "source_id": "SUP-005_ING-007_v2.txt",
            "excerpt": "CONTAINS MILK,  SOY AND HAZELNUTS."
        }

        result = validate_reference(
            reference, SOURCE_INDEX
        )

        self.assertEqual(
            result["status"], "VALID"
        )


    def test_empty_evidence(self):

        agent_output = {
            "execution_status": "SUCCESS",
            "result": {
                "affected_products": [
                    {
                        "product_id": "PRD-002",
                        "evidence": []
                    }
                ]
            }
        }

        result = validate_agent_evidence(
            agent_output, SOURCE_INDEX
        )

        self.assertEqual(
            result["validation_status"],
            "ISSUES_FOUND"
        )

        self.assertEqual(
            result["details"][0]["status"],
            "MISSING_EVIDENCE"
        )


    def test_mixed_references(self):

        agent_output = {
            "execution_status": "SUCCESS",
            "result": {
                "affected_products": [
                    {
                        "product_id": "PRD-002",
                        "evidence": [
                            {
                                "source_id":
                                    "SUP-005_ING-007_v2.txt",

                                "excerpt":
                                    "Contains milk, soy and hazelnuts."
                            },
                            {
                                "source_id":
                                    "FAKE-DOCUMENT.txt",

                                "excerpt":
                                    "Contains peanuts."
                            }
                        ]
                    }
                ]
            }
        }

        result = validate_agent_evidence(
            agent_output, SOURCE_INDEX
        )

        self.assertEqual(
            result["total_references"], 2
        )

        self.assertEqual(
            result["valid_references"], 1
        )

        self.assertEqual(
            result["flagged_references"], 1
        )

        self.assertEqual(
            result["validation_status"],
            "ISSUES_FOUND"
        )


    def test_failed_agent(self):

        agent_output = {
            "execution_status": "FAILED"
        }

        result = validate_agent_evidence(
            agent_output, SOURCE_INDEX
        )

        self.assertEqual(
            result["validation_status"],
            "NOT_VALIDATED"
        )


    def test_no_references(self):

        agent_output = {
            "execution_status": "SUCCESS",
            "result": {
                "summary": "No references provided."
            }
        }

        result = validate_agent_evidence(
            agent_output, SOURCE_INDEX
        )

        self.assertEqual(
            result["validation_status"],
            "NO_REFERENCES"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
