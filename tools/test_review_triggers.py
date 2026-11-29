
import unittest

from tools.case_evidence import build_evidence
from tools.source_index import build_source_index


class TestReviewTriggers(unittest.TestCase):

    def make_case(self, trigger):

        return {
            "case_id": "REVIEW-TEST-001",
            "trigger_type": trigger,
            "product_id": "PRD-002",
            "draft_labels": {
                "PRD-002": {
                    "label_id": "LBL-PRD-002-TEST",
                    "product_id": "PRD-002",
                    "declared_allergen_ids": [
                        "ALG-001",
                        "ALG-002",
                        "ALG-003"
                    ]
                }
            }
        }

    def test_label_review(self):

        case = self.make_case("label_review")

        evidence = build_evidence(case)

        self.assertNotIn(
            "Explicit supported trigger_type required",
            evidence["missing_evidence"]
        )

        self.assertEqual(
            evidence["recipes"][0]["product_id"],
            "PRD-002"
        )

        index = build_source_index(evidence)

        self.assertIn(
            "LBL-PRD-002-TEST",
            index
        )

    def test_production_review(self):

        case = self.make_case("production_review")

        evidence = build_evidence(case)

        self.assertNotIn(
            "Explicit supported trigger_type required",
            evidence["missing_evidence"]
        )

        index = build_source_index(evidence)

        self.assertIn("LINE-001", index)
        self.assertIn("PRD-001", index)
        self.assertIn("PRD-003", index)

        self.assertGreater(
            len(evidence["cleaning_records"]),
            0
        )

    def test_no_unnecessary_specification_requirement(self):

        for trigger in (
            "label_review",
            "production_review"
        ):

            with self.subTest(trigger=trigger):

                evidence = build_evidence(
                    self.make_case(trigger)
                )

                self.assertNotIn(
                    "Missing or unsupported previous specification",
                    evidence["missing_evidence"]
                )

                self.assertNotIn(
                    "Missing or unsupported proposed specification",
                    evidence["missing_evidence"]
                )

    def test_production_review_missing_cleaning(self):

        case = self.make_case("production_review")

        case["cleaning_records_override"] = []

        evidence = build_evidence(case)

        self.assertEqual(
            evidence["cleaning_records"],
            []
        )

        self.assertIn(
            "No cleaning records available: LINE-001",
            evidence["missing_evidence"]
        )

    def test_missing_target_product(self):

        case = self.make_case("label_review")

        case["product_id"] = "UNKNOWN-PRODUCT"

        evidence = build_evidence(case)

        self.assertIn(
            "Target product recipe missing",
            evidence["missing_evidence"]
        )

    def test_unsupported_trigger(self):

        case = self.make_case("invalid_trigger")

        evidence = build_evidence(case)

        self.assertIn(
            "Explicit supported trigger_type required",
            evidence["missing_evidence"]
        )


if __name__ == "__main__":

    unittest.main()
