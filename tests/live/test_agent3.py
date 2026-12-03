from pathlib import Path

import json

from tools.case_evidence import build_evidence

from agents.compliance_verifier_agent import (
    run_compliance_verifier_agent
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


    # Load Agent 1's genuine previous output.
    print("\nLoading saved Agent 1 output...")

    with open(
        str(REPO_ROOT / "test_fixtures" / "agent1_DEV-001.json"),
        "r",
        encoding="utf-8"
    ) as file:

        agent1_result = json.load(file)


    # Load Agent 2's genuine previous output.
    print("Loading saved Agent 2 output...")

    with open(
        str(REPO_ROOT / "test_fixtures" / "agent2_DEV-001.json"),
        "r",
        encoding="utf-8"
    ) as file:

        agent2_result = json.load(file)


    # Check that both fixtures belong to this case.
    for result in [agent1_result, agent2_result]:

        if result.get("execution_status") != "SUCCESS":
            raise SystemExit("Invalid upstream agent fixture.")

        if result["result"]["case_id"] != case["case_id"]:
            raise SystemExit("Fixture case ID mismatch.")


    print("Agent 1 status:", agent1_result["execution_status"])
    print("Agent 2 status:", agent2_result["execution_status"])


    # Execute Agent 3.
    print("\nRunning Agent 3...")

    agent3_result = run_compliance_verifier_agent(
        evidence,
        agent1_result,
        agent2_result
    )


    print("\n--- AGENT 3 OUTPUT ---")

    print(json.dumps(
        agent3_result,
        indent=4,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
