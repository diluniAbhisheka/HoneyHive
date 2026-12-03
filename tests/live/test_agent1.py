
import json

from tools.case_evidence import build_evidence
from agents.ingredient_recipe_agent import (
    run_ingredient_recipe_agent
)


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
    print("\nCollecting evidence...")

    evidence = build_evidence(case)

    print("Evidence collected.")
    print("\nRunning Agent 1...")

    result = run_ingredient_recipe_agent(evidence)

    print("\n--- AGENT 1 OUTPUT ---")

    print(json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
