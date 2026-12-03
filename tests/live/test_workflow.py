
import json

from workflow.graph import workflow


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
            "declared_allergen_ids": [
                "ALG-001",
                "ALG-002",
                "ALG-003",
                "ALG-004"
            ],
            "display_text": "Wheat, Milk, Egg, Soy",
            "status": "SIMULATED_DRAFT"
        }
    }
}


def main() -> None:
    print("\nStarting multi-agent workflow...\n")


    result = workflow.invoke(
        {"case": case},
        config={"recursion_limit": 25}
    )


    print("\n--- EXECUTION LOG ---")

    print(json.dumps(
        result.get("execution_log", []),
        indent=4
    ))


    print("\n--- FINAL QA REPORT ---")

    print(json.dumps(
        result["final_report"],
        indent=4,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
