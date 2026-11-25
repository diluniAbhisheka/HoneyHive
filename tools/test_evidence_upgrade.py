
import unittest

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.case_evidence import build_evidence
from tools.data_loader import load_dataset
from tools.source_index import build_source_index


class TestEvidenceUpgrade(unittest.TestCase):

    def setUp(self):

        self.case = {
            "case_id": "UPGRADE-TEST-001",
            "trigger_type": "supplier_change",
            "ingredient_id": "ING-007",
            "old_specification":
                "SUP-005_ING-007_v1.txt",
            "new_specification":
                "SUP-005_ING-007_v2.txt",
            "draft_labels": {
                "PRD-002": {
                    "label_id": "LBL-PRD-002-V2",
                    "product_id": "PRD-002",
                    "declared_allergen_ids": [
                        "ALG-001",
                        "ALG-002",
                        "ALG-003",
                        "ALG-004"
                    ]
                }
            }
        }

    # ------------------------------------
    # SHARED-LINE EVIDENCE
    # ------------------------------------

    def test_shared_line_products(self):

        result = build_evidence(self.case)

        product_ids = {
            p["product_id"]
            for p in result["shared_line_products"]
        }

        self.assertEqual(
            product_ids,
            {"PRD-001", "PRD-003"}
        )

    def test_shared_line_recipes(self):

        result = build_evidence(self.case)

        product_ids = {
            r["product_id"]
            for r in result["shared_line_recipes"]
        }

        self.assertEqual(
            product_ids,
            {"PRD-001", "PRD-003"}
        )

    def test_ingredient_completeness(self):

        result = build_evidence(self.case)

        collected = {
            i["ingredient_id"]
            for i in result["ingredients"]
        }

        expected = {
            ingredient_id
            for recipe in (
                result["recipes"]
                + result["proposed_recipes"]
                + result["shared_line_recipes"]
            )
            for ingredient_id in recipe["ingredient_ids"]
        }

        self.assertEqual(collected, expected)

    def test_shared_line_source_index(self):

        result = build_evidence(self.case)

        index = build_source_index(result)

        for source_id in (
            "PRD-001",
            "PRD-003",
            "RCP-001",
            "RCP-003"
        ):

            self.assertIn(source_id, index)

    # ------------------------------------
    # PRODUCTION OVERRIDES
    # ------------------------------------

    def test_production_line_override(self):

        case = deepcopy(self.case)

        case["production_line_overrides"] = [{
            "production_line_id": "LINE-001",
            "handled_allergen_ids": [
                "ALG-001",
                "ALG-002",
                "ALG-003",
                "ALG-004",
                "ALG-006"
            ]
        }]

        result = build_evidence(case)

        self.assertIn(
            "ALG-006",
            result["production_lines"][0][
                "handled_allergen_ids"
            ]
        )

    # ------------------------------------
    # CLEANING OVERRIDES
    # ------------------------------------

    def test_cleaning_override(self):

        case = deepcopy(self.case)

        case["cleaning_records_override"] = [{
            "cleaning_record_id": "CLN-TEST-001",
            "line_id": "LINE-001",
            "status": "MISSING",
            "notes": "Synthetic test record"
        }]

        result = build_evidence(case)

        self.assertEqual(
            len(result["cleaning_records"]),
            1
        )

        self.assertEqual(
            result["cleaning_records"][0][
                "cleaning_record_id"
            ],
            "CLN-TEST-001"
        )

        index = build_source_index(result)

        self.assertIn("CLN-TEST-001", index)

    def test_missing_cleaning_records(self):

        case = deepcopy(self.case)

        case["cleaning_records_override"] = []

        result = build_evidence(case)

        self.assertEqual(
            result["cleaning_records"],
            []
        )

        self.assertIn(
            "No cleaning records available: LINE-001",
            result["missing_evidence"]
        )

    def test_master_data_unchanged(self):

        original = load_dataset(
            include_scenarios=False
        )

        snapshot = deepcopy(original)

        case = deepcopy(self.case)

        case["production_line_overrides"] = [{
            "production_line_id": "LINE-001",
            "handled_allergen_ids": ["ALG-008"]
        }]

        case["cleaning_records_override"] = []

        with patch(
            "tools.case_evidence.load_dataset",
            return_value=original
        ):

            build_evidence(case)

        self.assertEqual(original, snapshot)

        self.assertEqual(
            load_dataset(include_scenarios=False),
            snapshot
        )

    # ------------------------------------
    # TEMPORARY DOCUMENT TEST HELPER
    # ------------------------------------

    def document_test(self, files, documents):

        with TemporaryDirectory() as directory:

            root = Path(directory)

            folder = (
                root
                / "suppliers"
                / "specifications"
            )

            folder.mkdir(parents=True)

            for filename, content in files.items():

                path = folder / filename

                if isinstance(content, bytes):

                    path.write_bytes(content)

                else:

                    path.write_text(
                        content,
                        encoding="utf-8"
                    )

            case = deepcopy(self.case)

            case["supporting_documents"] = documents

            with patch(
                "tools.case_evidence.DATA_DIR",
                root
            ):

                return build_evidence(case)

    # ------------------------------------
    # TRANSLATION DOCUMENT ROLES
    # ------------------------------------

    def test_translation_document_roles(self):

        result = self.document_test(

            {
                "source.txt": "Contains milk and soy.",
                "translation.txt": "Contains milk."
            },

            [
                {
                    "document_id": "source.txt",
                    "role": "source_language"
                },
                {
                    "document_id": "translation.txt",
                    "role": "translated"
                }
            ]
        )

        roles = {
            d["document_id"]: d["role"]
            for d in result["specifications"]
        }

        self.assertEqual(
            roles["source.txt"],
            "source_language"
        )

        self.assertEqual(
            roles["translation.txt"],
            "translated"
        )

    # ------------------------------------
    # TXT DOCUMENT EXTRACTION
    # ------------------------------------

    def test_txt_extraction(self):

        result = self.document_test(

            {
                "test.txt":
                    "Contains milk, soy and hazelnuts."
            },

            [{
                "document_id": "test.txt",
                "role": "supporting"
            }]
        )

        index = build_source_index(result)

        self.assertEqual(
            index["test.txt"],
            "Contains milk, soy and hazelnuts."
        )

    # ------------------------------------
    # PDF DOCUMENT TESTS
    # ------------------------------------

    def test_pdf_extraction(self):

        import pymupdf

        with pymupdf.open() as document:

            page = document.new_page()

            page.insert_text(
                (72, 72),
                "Contains milk and hazelnuts."
            )

            pdf_bytes = document.tobytes()

        result = self.document_test(

            {"test.pdf": pdf_bytes},

            [{
                "document_id": "test.pdf",
                "role": "supporting"
            }]
        )

        index = build_source_index(result)

        self.assertIn(
            "Contains milk and hazelnuts.",
            index["test.pdf"]
        )

    def test_empty_pdf(self):

        import pymupdf

        with pymupdf.open() as document:

            document.new_page()

            pdf_bytes = document.tobytes()

        result = self.document_test(

            {"empty.pdf": pdf_bytes},

            [{
                "document_id": "empty.pdf",
                "role": "supporting"
            }]
        )

        self.assertIn(
            "No extractable text: empty.pdf",
            result["missing_evidence"]
        )

        self.assertNotIn(
            "empty.pdf",
            build_source_index(result)
        )

    # ------------------------------------
    # INVALID DOCUMENT HANDLING
    # ------------------------------------

    def test_missing_document(self):

        result = self.document_test(

            {},

            [{
                "document_id": "missing.txt",
                "role": "supporting"
            }]
        )

        self.assertIn(
            "Specification not found: missing.txt",
            result["missing_evidence"]
        )

    def test_unsupported_file_type(self):

        result = self.document_test(

            {"test.exe": "Unsupported file"},

            [{
                "document_id": "test.exe",
                "role": "supporting"
            }]
        )

        self.assertIn(
            "Missing or unsupported supporting specification",
            result["missing_evidence"]
        )

        self.assertNotIn(
            "test.exe",
            build_source_index(result)
        )

    def test_path_traversal(self):

        for filename in (
            "../private.txt",
            "..\\private.txt",
            "../../gold/gold_answers.json"
        ):

            with self.subTest(filename=filename):

                result = self.document_test(

                    {},

                    [{
                        "document_id": filename,
                        "role": "supporting"
                    }]
                )

                self.assertIn(
                    "Missing or unsupported supporting specification",
                    result["missing_evidence"]
                )

                self.assertNotIn(
                    filename,
                    build_source_index(result)
                )

    # ------------------------------------
    # NEW PRODUCT
    # ------------------------------------

    def test_new_product_registration(self):

        case = {
            "case_id": "NEW-TEST-001",
            "trigger_type": "new_product",
            "product_id": "NEW-001",
            "product_name": "Test Biscuit",
            "recipe_ingredient_ids": [
                "ING-001",
                "ING-007"
            ],
            "production_line_id": "LINE-001"
        }

        result = build_evidence(case)

        index = build_source_index(result)

        self.assertIn("NEW-001", index)

        self.assertIn(
            "RECIPE-NEW-001-PROPOSED",
            index
        )

        self.assertEqual(
            index["NEW-001"]["status"],
            "PROPOSED"
        )

        self.assertEqual(
            index["RECIPE-NEW-001-PROPOSED"][
                "ingredient_ids"
            ],
            ["ING-001", "ING-007"]
        )

    # ------------------------------------
    # SUBSTITUTION DOCUMENT
    # ------------------------------------

    def test_substitution_specification(self):

        case = {
            "case_id": "SUB-TEST-001",
            "trigger_type": "substitution",
            "product_id": "PRD-001",
            "ingredient_id": "ING-004",
            "substitute_id": "ING-011"
        }

        with TemporaryDirectory() as directory:

            root = Path(directory)

            folder = (
                root
                / "suppliers"
                / "specifications"
            )

            folder.mkdir(parents=True)

            filename = "substitute.txt"

            (folder / filename).write_text(
                "Synthetic sunflower oil specification.",
                encoding="utf-8"
            )

            case["supporting_documents"] = [{
                "document_id": filename,
                "role": "substitute_specification"
            }]

            with patch(
                "tools.case_evidence.DATA_DIR",
                root
            ):

                result = build_evidence(case)

        self.assertIn(
            "ING-011",
            result["proposed_recipes"][0][
                "ingredient_ids"
            ]
        )

        self.assertNotIn(
            "ING-004",
            result["proposed_recipes"][0][
                "ingredient_ids"
            ]
        )

        self.assertTrue(
            any(
                document["document_id"] == filename
                and document["role"]
                == "substitute_specification"
                for document in result["specifications"]
            )
        )

        self.assertEqual(
            result["substitution_rules"][0][
                "substitution_id"
            ],
            "SUB-004"
        )


if __name__ == "__main__":

    unittest.main()
