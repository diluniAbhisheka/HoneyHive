
import unittest

from tools.evidence_validator import validate_reference
from tools.evidence_coverage import validate_evidence_coverage


SOURCE_INDEX = {

    "RCP-002": {
        "recipe_id": "RCP-002",
        "product_id": "PRD-002",
        "ingredient_ids": [
            "ING-001",
            "ING-004",
            "ING-007"
        ]
    },

    "LINE-001": {
        "production_line_id": "LINE-001",
        "handled_allergen_ids": [
            "ALG-001",
            "ALG-002"
        ]
    },

    "CLN-001": {
        "cleaning_record_id": "CLN-001",
        "verification_status": "PASS"
    },

    "LBL-PRD-002-V2": {
        "label_id": "LBL-PRD-002-V2",
        "declared_allergen_ids": [
            "ALG-001",
            "ALG-002"
        ]
    },

    "SPEC-001.txt":
        "Contains milk, soy and hazelnuts."
}


def structured_ref(source_id, field, value, operator):

    return {
        "source_id": source_id,
        "field": field,
        "value": value,
        "operator": operator
    }


class TestStructuredEvidence(unittest.TestCase):

    def test_valid_contains(self):

        reference = structured_ref(
            "RCP-002",
            "ingredient_ids",
            "ING-007",
            "contains"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "VALID"
        )


    def test_invalid_contains(self):

        reference = structured_ref(
            "RCP-002",
            "ingredient_ids",
            "ING-999",
            "contains"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "VALUE_MISMATCH"
        )


    def test_valid_equals(self):

        reference = structured_ref(
            "CLN-001",
            "verification_status",
            "PASS",
            "equals"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "VALID"
        )


    def test_invalid_equals(self):

        reference = structured_ref(
            "CLN-001",
            "verification_status",
            "FAIL",
            "equals"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "VALUE_MISMATCH"
        )


    def test_unknown_field(self):

        reference = structured_ref(
            "RCP-002",
            "fake_field",
            "ING-007",
            "equals"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "UNKNOWN_FIELD"
        )


    def test_invalid_operator(self):

        reference = structured_ref(
            "RCP-002",
            "ingredient_ids",
            "ING-007",
            "invalid"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "INVALID_OPERATOR"
        )


    def test_wrong_source_type(self):

        reference = structured_ref(
            "SPEC-001.txt",
            "ingredient_ids",
            "ING-007",
            "contains"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "SOURCE_TYPE_MISMATCH"
        )


    def test_missing_value(self):

        reference = structured_ref(
            "RCP-002",
            "ingredient_ids",
            None,
            "contains"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "MISSING_VALUE"
        )


    def test_wrong_operator_type(self):

        reference = structured_ref(
            "RCP-002",
            "product_id",
            "PRD-002",
            "contains"
        )

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "OPERATOR_TYPE_MISMATCH"
        )


    def test_ambiguous_reference(self):

        reference = structured_ref(
            "RCP-002",
            "ingredient_ids",
            "ING-007",
            "contains"
        )

        reference["excerpt"] = "Some text"

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "AMBIGUOUS_REFERENCE"
        )


    def test_legacy_text_reference(self):

        reference = {
            "source_id": "SPEC-001.txt",
            "excerpt": "Contains milk, soy and hazelnuts."
        }

        self.assertEqual(
            validate_reference(
                reference, SOURCE_INDEX
            )["status"],
            "VALID"
        )


    def test_coverage_pass(self):

        agent_output = {
            "execution_status": "SUCCESS",
            "result": {
                "production_line_impacts": [
                    {
                        "production_line_id": "LINE-001",
                        "evidence": [
                            structured_ref(
                                "LINE-001",
                                "production_line_id",
                                "LINE-001",
                                "equals"
                            )
                        ]
                    }
                ]
            }
        }

        result = validate_evidence_coverage(
            agent_output,
            SOURCE_INDEX
        )

        self.assertEqual(
            result["coverage_status"],
            "COVERAGE_CHECKS_PASSED"
        )


    def test_coverage_missing_source(self):

        agent_output = {
            "execution_status": "SUCCESS",
            "result": {
                "production_line_impacts": [
                    {
                        "production_line_id": "LINE-001",
                        "evidence": [
                            {
                                "source_id": "SPEC-001.txt",
                                "excerpt": "Contains milk, soy and hazelnuts."
                            }
                        ]
                    }
                ]
            }
        }

        result = validate_evidence_coverage(
            agent_output,
            SOURCE_INDEX
        )

        self.assertEqual(
            result["coverage_status"],
            "COVERAGE_GAPS_FOUND"
        )

        self.assertEqual(
            result["issues"][0]["required_source_id"],
            "LINE-001"
        )


    def test_coverage_invalid_reference(self):

        agent_output = {
            "execution_status": "SUCCESS",
            "result": {
                "cleaning_assessments": [
                    {
                        "cleaning_record_id": "CLN-001",
                        "evidence": [
                            structured_ref(
                                "CLN-001",
                                "verification_status",
                                "FAIL",
                                "equals"
                            )
                        ]
                    }
                ]
            }
        }

        result = validate_evidence_coverage(
            agent_output,
            SOURCE_INDEX
        )

        self.assertEqual(
            result["coverage_status"],
            "COVERAGE_GAPS_FOUND"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
