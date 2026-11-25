
import unittest

from pydantic import ValidationError
from agents.schemas import CrossContactRisk


class TestSchemaCompatibility(unittest.TestCase):

    def setUp(self):
        self.risk = {
            "production_line_id": "LINE-001",
            "source_product_id": "PRD-002",
            "potentially_affected_product_id": "PRD-001",
            "allergen_id": "ALG-007",
            "allergen_name": "Sesame",
            "risk_level": "HIGH",
            "explanation": "Potential exposure requiring QA review.",
            "evidence": [
                {
                    "source_id": "LINE-001",
                    "field": "production_line_id",
                    "value": "LINE-001",
                    "operator": "equals"
                }
            ]
        }

    def test_known_source_product(self):
        result = CrossContactRisk.model_validate(self.risk)

        self.assertEqual(
            result.source_product_id,
            "PRD-002"
        )

    def test_unknown_source_product(self):
        self.risk["source_product_id"] = None

        result = CrossContactRisk.model_validate(self.risk)

        self.assertIsNone(result.source_product_id)

    def test_unknown_source_serialization(self):
        self.risk["source_product_id"] = None

        result = CrossContactRisk.model_validate(self.risk)
        output = result.model_dump()

        self.assertIn("source_product_id", output)
        self.assertIsNone(output["source_product_id"])

    def test_source_product_field_is_required(self):
        del self.risk["source_product_id"]

        with self.assertRaises(ValidationError):
            CrossContactRisk.model_validate(self.risk)

    def test_invalid_source_product_type(self):
        self.risk["source_product_id"] = ["PRD-002"]

        with self.assertRaises(ValidationError):
            CrossContactRisk.model_validate(self.risk)

    def test_unknown_source_preserves_risk(self):
        self.risk["source_product_id"] = None

        result = CrossContactRisk.model_validate(self.risk)

        self.assertEqual(result.risk_level, "HIGH")
        self.assertEqual(result.allergen_id, "ALG-007")
        self.assertEqual(
            result.potentially_affected_product_id,
            "PRD-001"
        )


if __name__ == "__main__":
    unittest.main()
