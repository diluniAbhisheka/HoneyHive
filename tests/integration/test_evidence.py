"""Offline integration script verifying evidence assembly on DEV-001."""

import json
from tools.case_evidence import build_evidence

case = {
    "case_id": "DEV-001",
    "trigger_type": "supplier_change",
    "ingredient_id": "ING-007",
    "old_specification": "SUP-005_ING-007_v1.txt",
    "new_specification": "SUP-005_ING-007_v2.txt",
    "draft_labels": {
        "PRD-002": {
            "label_id": "LBL-PRD-002-V2",
            "product_id": "PRD-002",
            "version": "2.0",
            "declared_allergen_ids": ["ALG-001", "ALG-002", "ALG-003", "ALG-004"],
            "display_text": "Wheat, Milk, Egg, Soy",
            "status": "SIMULATED_DRAFT",
        }
    },
}


def main() -> None:
    result = build_evidence(case)

    print("\n--- SUPPLIER SPECIFICATIONS ---")
    for spec in result["specifications"]:
        print("Document:", spec["document_id"])
        print("Role:", spec["role"])
        print("Content:", spec["text"])
        print()

    print("--- PRODUCT LABELS ---")
    print(json.dumps(result["labels"], indent=4))

    print("\n--- MISSING EVIDENCE ---")
    print(result["missing_evidence"])

    print("\n--- REVIEW STATUS ---")
    print(result["review_status"])


if __name__ == "__main__":
    main()
