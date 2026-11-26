import unittest

from tools.case_evidence import build_evidence
from tools.source_index import build_source_index


def make_case():

    return {
        "case_id": "UPLOAD-TEST-001",
        "trigger_type": "supplier_change",
        "ingredient_id": "ING-007",
        "product_id": "PRD-002",
        "old_specification": "SUP-005_ING-007_v1.txt",
        "new_specification": "SUP-005_ING-007_v2.txt",
        "draft_labels": {
            "PRD-002": {
                "label_id": "LBL-PRD-002-UPLOAD-TEST",
                "product_id": "PRD-002",
                "version": "2.0",
                "declared_allergen_ids": [
                    "ALG-001",
                    "ALG-002",
                    "ALG-003",
                    "ALG-004"
                ],
                "display_text": "Wheat, Milk, Egg, Soy",
                "status": "DRAFT"
            }
        }
    }


def make_document(
    filename="uploaded_spec.txt",
    role="proposed",
    text="Contains milk, soy and hazelnuts."
):

    return {
        "document_id": filename,
        "role": role,
        "text": text
    }


class UploadedEvidenceTests(unittest.TestCase):

    def test_uploaded_specification_included(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document()
        ]

        evidence = build_evidence(case)

        uploaded = [
            d for d in evidence["specifications"]
            if d.get("source_type") == "USER_UPLOAD"
        ]

        self.assertEqual(len(uploaded), 1)
        self.assertIn("hazelnuts", uploaded[0]["text"])

    def test_uploaded_proposed_overrides_repository(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document()
        ]

        evidence = build_evidence(case)

        proposed = [
            d for d in evidence["specifications"]
            if d["role"] == "proposed"
        ]

        self.assertEqual(len(proposed), 1)
        self.assertEqual(
            proposed[0]["source_type"],
            "USER_UPLOAD"
        )

    def test_uploaded_previous_overrides_repository(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document(
                role="previous",
                text="Contains milk and soy."
            )
        ]

        evidence = build_evidence(case)

        previous = [
            d for d in evidence["specifications"]
            if d["role"] == "previous"
        ]

        self.assertEqual(len(previous), 1)
        self.assertEqual(
            previous[0]["source_type"],
            "USER_UPLOAD"
        )

    def test_both_uploaded_specifications(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document(
                "previous.txt",
                "previous",
                "Contains milk and soy."
            ),
            make_document(
                "proposed.txt",
                "proposed",
                "Contains milk, soy and hazelnuts."
            )
        ]

        evidence = build_evidence(case)

        self.assertEqual(
            len(evidence["specifications"]),
            2
        )

        self.assertTrue(
            all(
                d.get("source_type") == "USER_UPLOAD"
                for d in evidence["specifications"]
            )
        )

    def test_supporting_document_included(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document(
                "supporting.pdf",
                "supporting",
                "Supplier allergen declaration."
            )
        ]

        evidence = build_evidence(case)

        self.assertTrue(
            any(
                d.get("original_filename")
                == "supporting.pdf"
                for d in evidence["specifications"]
            )
        )

    def test_duplicate_filenames_have_unique_ids(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document("same.txt", "previous"),
            make_document("same.txt", "proposed")
        ]

        evidence = build_evidence(case)

        ids = [
            d["document_id"]
            for d in evidence["specifications"]
        ]

        self.assertEqual(len(ids), len(set(ids)))

    def test_uploaded_document_registered_in_source_index(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document()
        ]

        evidence = build_evidence(case)
        index = build_source_index(evidence)

        self.assertIn(
            "UPLOAD-001-uploaded_spec.txt",
            index
        )

    def test_empty_uploaded_text_reported(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document(text="   ")
        ]

        evidence = build_evidence(case)

        self.assertTrue(
            any(
                "No extractable text" in gap
                for gap in evidence["missing_evidence"]
            )
        )

    def test_invalid_filename_reported(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document("../unsafe.txt")
        ]

        evidence = build_evidence(case)

        self.assertIn(
            "Invalid uploaded document filename",
            evidence["missing_evidence"]
        )

    def test_invalid_role_reported(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document(role="invalid")
        ]

        evidence = build_evidence(case)

        self.assertTrue(
            any(
                "Unsupported uploaded document role" in gap
                for gap in evidence["missing_evidence"]
            )
        )

    def test_repository_cases_still_work(self):

        case = make_case()

        evidence = build_evidence(case)

        self.assertEqual(
            len(evidence["specifications"]),
            2
        )

        self.assertFalse(
            any(
                d.get("source_type") == "USER_UPLOAD"
                for d in evidence["specifications"]
            )
        )

    def test_human_review_remains_required(self):

        case = make_case()

        case["uploaded_documents"] = [
            make_document()
        ]

        evidence = build_evidence(case)

        self.assertEqual(
            evidence["review_status"],
            "HUMAN_REVIEW_REQUIRED"
        )


if __name__ == "__main__":
    unittest.main()
