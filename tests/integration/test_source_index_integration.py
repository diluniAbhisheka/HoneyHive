
import json

from tools.case_evidence import build_evidence
from tools.source_index import build_source_index
from tools.evidence_validator import validate_reference


case = {
    "case_id": "DEV-001",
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
            "version": "2.0",

            "declared_allergen_ids": [
                "ALG-001",
                "ALG-002",
                "ALG-003",
                "ALG-004"
            ],

            "display_text":
                "Wheat, Milk, Egg, Soy",

            "status": "SIMULATED_DRAFT"
        }
    }
}


def main() -> None:
    print("Collecting original evidence...")

    evidence = build_evidence(case)

    print("Building source index...")

    source_index = build_source_index(evidence)


    print("\n--- REGISTERED SOURCE IDS ---")

    for source_id in sorted(source_index):

        print(source_id)


    print("\nTotal sources:", len(source_index))


    # Check that important sources exist.

    expected_sources = [
        "SUP-005_ING-007_v1.txt",
        "SUP-005_ING-007_v2.txt",
        "ING-007",
        "RCP-002",
        "PRD-002",
        "LINE-001",
        "CLN-001",
        "CLN-002",
        "LBL-PRD-002-V1",
        "LBL-PRD-002-V2",
        "ALG-006"
    ]


    print("\n--- SOURCE AVAILABILITY CHECKS ---")

    passed = 0

    for source_id in expected_sources:

        if source_id in source_index:

            print(f"PASS: {source_id}")

            passed += 1

        else:

            print(f"FAIL: {source_id}")


    print(
        f"\nSource checks: "
        f"{passed}/{len(expected_sources)}"
    )


    print("\n--- REAL REFERENCE VALIDATION ---")

    reference = {
        "source_id": "SUP-005_ING-007_v2.txt",

        "excerpt":
            "Allergen statement: Contains milk, soy and hazelnuts."
    }

    result = validate_reference(
        reference,
        source_index
    )

    print(json.dumps(result, indent=4))


    if (
        passed == len(expected_sources)
        and result["status"] == "VALID"
    ):

        print("\nSOURCE INDEX INTEGRATION PASSED")

    else:

        print("\nSOURCE INDEX INTEGRATION FAILED")

        raise SystemExit(1)


if __name__ == "__main__":
    main()
