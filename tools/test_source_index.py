
import unittest

from tools.source_index import build_source_index


class TestSourceIndex(unittest.TestCase):

    def test_supplier_specification(self):

        evidence = {
            "specifications": [
                {
                    "document_id": "SPEC-001.txt",
                    "role": "proposed",
                    "text": "Contains milk and hazelnuts."
                }
            ]
        }

        index = build_source_index(evidence)

        self.assertEqual(
            index["SPEC-001.txt"],
            "Contains milk and hazelnuts."
        )


    def test_structured_records(self):

        evidence = {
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
                {"recipe_id": "RCP-002"}
            ],
            "products": [
                {"product_id": "PRD-002"}
            ],
            "production_lines": [
                {"production_line_id": "LINE-001"}
            ],
            "cleaning_records": [
                {"cleaning_record_id": "CLN-001"}
            ],
            "substitution_rules": [
                {"rule_id": "SUB-004"}
            ]
        }

        index = build_source_index(evidence)

        expected_ids = [
            "ING-007",
            "SUP-005",
            "ALG-006",
            "RCP-002",
            "PRD-002",
            "LINE-001",
            "CLN-001",
            "SUB-004"
        ]

        for source_id in expected_ids:

            self.assertIn(source_id, index)


    def test_nested_labels(self):

        evidence = {
            "labels": [
                {
                    "product_id": "PRD-002",
                    "baseline": {
                        "label_id": "LBL-PRD-002-V1"
                    }
                },
                {
                    "product_id": "PRD-002",
                    "draft": {
                        "label_id": "LBL-PRD-002-V2"
                    }
                }
            ]
        }

        index = build_source_index(evidence)

        self.assertIn(
            "LBL-PRD-002-V1", index
        )

        self.assertIn(
            "LBL-PRD-002-V2", index
        )


    def test_proposed_recipe(self):

        evidence = {
            "recipes": [
                {
                    "recipe_id": "RCP-001",
                    "ingredient_ids": ["ING-004"]
                }
            ],
            "proposed_recipes": [
                {
                    "recipe_id": "RCP-001",
                    "ingredient_ids": ["ING-011"],
                    "status": "PROPOSED"
                }
            ]
        }

        index = build_source_index(evidence)

        self.assertEqual(
            index["RCP-001"]["ingredient_ids"],
            ["ING-004"]
        )

        self.assertEqual(
            index["RCP-001-PROPOSED"]["ingredient_ids"],
            ["ING-011"]
        )


    def test_new_product_recipe(self):

        evidence = {
            "recipes": [
                {
                    "product_id": "PRD-NEW",
                    "ingredient_ids": ["ING-001"],
                    "status": "PROPOSED"
                }
            ]
        }

        index = build_source_index(evidence)

        self.assertIn(
            "RECIPE-PRD-NEW-PROPOSED",
            index
        )


    def test_duplicate_identical_sources(self):

        document = {
            "document_id": "SPEC-001.txt",
            "text": "Contains milk."
        }

        evidence = {
            "specifications": [
                document,
                document
            ]
        }

        index = build_source_index(evidence)

        self.assertEqual(len(index), 1)


    def test_conflicting_sources(self):

        evidence = {
            "specifications": [
                {
                    "document_id": "SPEC-001.txt",
                    "text": "Contains milk."
                },
                {
                    "document_id": "SPEC-001.txt",
                    "text": "Contains peanuts."
                }
            ]
        }

        with self.assertRaises(ValueError):

            build_source_index(evidence)


    def test_original_evidence_unchanged(self):

        evidence = {
            "ingredients": [
                {
                    "ingredient_id": "ING-007",
                    "name": "Chocolate Chips"
                }
            ]
        }

        index = build_source_index(evidence)

        index["ING-007"]["name"] = "Changed"

        self.assertEqual(
            evidence["ingredients"][0]["name"],
            "Chocolate Chips"
        )


    def test_empty_evidence(self):

        index = build_source_index({})

        self.assertEqual(index, {})


if __name__ == "__main__":

    unittest.main(verbosity=2)
