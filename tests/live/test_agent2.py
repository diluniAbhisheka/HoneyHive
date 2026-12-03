from pathlib import Path

import json

from tools.case_evidence import build_evidence

from agents.production_risk_agent import (
    run_production_risk_agent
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

REPO_ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    print("\nCollecting evidence...")

    evidence = build_evidence(case)

    print("Evidence collected.")


    # Load saved Agent 1 output
    print("\nLoading saved Agent 1 output...")

    with open(
        str(REPO_ROOT / "test_fixtures" / "agent1_DEV-001.json"),
        "r",
        encoding="utf-8"
    ) as file:
        agent1_result = json.load(file)

    print(
        "Agent 1 status:",
        agent1_result["execution_status"]
    )

    if agent1_result["execution_status"] != "SUCCESS":

        print(json.dumps(agent1_result, indent=4))

        raise SystemExit(
            "Agent 1 failed. Workflow stopped."
        )


    # Run Agent 2
    print("\nRunning Agent 2...")

    agent2_result = run_production_risk_agent(
        evidence,
        agent1_result
    )


    print("\n--- AGENT 2 OUTPUT ---")

    print(json.dumps(
        agent2_result,
        indent=4,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
