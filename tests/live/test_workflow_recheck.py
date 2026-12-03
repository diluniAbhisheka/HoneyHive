from pathlib import Path

import json

from copy import deepcopy
from unittest.mock import patch

from workflow.graph import workflow

from agents.ingredient_recipe_agent import (
    run_ingredient_recipe_agent
)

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
    # Load deliberately corrupted test fixtures.

    with open(
        str(REPO_ROOT / "test_fixtures" / "agent1_DEV-001_corrupted.json"),
        "r",
        encoding="utf-8"
    ) as file:

        corrupted_agent1 = json.load(file)


    with open(
        str(REPO_ROOT / "test_fixtures" / "agent2_DEV-001_corrupted.json"),
        "r",
        encoding="utf-8"
    ) as file:

        corrupted_agent2 = json.load(file)


    call_counts = {
        "agent1": 0,
        "agent2": 0
    }

    received_instructions = {
        "agent1": None,
        "agent2": None
    }


    # First execution returns corrupted findings.
    # Subsequent execution calls the real AI agent.

    def test_agent1(evidence, recheck_request=None):

        call_counts["agent1"] += 1

        if call_counts["agent1"] == 1:

            print("Agent 1: Injecting corrupted findings.")

            return deepcopy(corrupted_agent1)

        print("Agent 1: Executing live recheck.")

        received_instructions["agent1"] = recheck_request

        return run_ingredient_recipe_agent(
            evidence,
            recheck_request=recheck_request
        )


    def test_agent2(
        evidence,
        agent1_output,
        recheck_request=None
    ):

        call_counts["agent2"] += 1

        if call_counts["agent2"] == 1:

            print("Agent 2: Injecting corrupted findings.")

            return deepcopy(corrupted_agent2)

        print("Agent 2: Executing live reassessment.")

        received_instructions["agent2"] = recheck_request

        return run_production_risk_agent(
            evidence,
            agent1_output,
            recheck_request=recheck_request
        )


    print("\nStarting automatic recheck test...\n")


    # Temporarily replace the agent functions
    # inside workflow.nodes for this test only.

    with patch(
        "workflow.nodes.run_ingredient_recipe_agent",
        side_effect=test_agent1
    ), patch(
        "workflow.nodes.run_production_risk_agent",
        side_effect=test_agent2
    ):

        result = workflow.invoke(
            {"case": case},
            config={"recursion_limit": 25}
        )


    report = result["final_report"]


    print("\n--- EXECUTION LOG ---")

    print(json.dumps(
        result.get("execution_log", []),
        indent=4
    ))


    print("\n--- FINAL QA REPORT ---")

    print(json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    ))


    if report["workflow_status"] != "COMPLETED":

        raise SystemExit(
            "Workflow execution incomplete. "
            "Recheck test is inconclusive."
        )


    agent1_products = result.get(
        "agent1_output", {}
    ).get("result", {}).get(
        "affected_products", []
    )


    agent2_risks = result.get(
        "agent2_output", {}
    ).get("result", {}).get(
        "cross_contact_risks", []
    )


    agent1_corrected = any(
        product["product_id"] == "PRD-002"
        and "ALG-006" in product["confirmed_allergen_ids"]
        and "ALG-006" in product["newly_introduced_allergen_ids"]
        for product in agent1_products
    )


    exposed_products = {
        risk["potentially_affected_product_id"]
        for risk in agent2_risks
        if risk["allergen_id"] == "ALG-006"
        and risk["production_line_id"] == "LINE-001"
    }


    agent2_corrected = {
        "PRD-001",
        "PRD-003"
    }.issubset(exposed_products)


    verifier_calls = sum(
        entry["node"] == "agent3"
        for entry in result.get("execution_log", [])
    )


    checks = {

        "Exactly one recheck round executed":
            report["recheck_count"] == 1,

        "Agent 1 executed twice":
            call_counts["agent1"] == 2,

        "Agent 2 executed twice":
            call_counts["agent2"] == 2,

        "Agent 3 executed twice":
            verifier_calls == 2,

        "Agent 1 received targeted instructions":
            bool(received_instructions["agent1"]),

        "Agent 2 received targeted instructions":
            bool(received_instructions["agent2"]),

        "Agent 1 corrected allergen findings":
            agent1_corrected,

        "Agent 2 corrected cross-contact findings":
            agent2_corrected,

        "Missing label allergen still detected":
            any(
                "ALG-006" in label["missing_allergen_ids"]
                for label in report["label_verifications"]
            ),

        "Human review preserved":
            report["review_status"]
            == "HUMAN_REVIEW_REQUIRED",

        "Production release not authorized":
            report["production_release_authorized"]
            is False
    }


    print("\n--- AUTOMATIC RECHECK TEST RESULTS ---")

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"{name}: {status}")


    print(
        f"\nTotal: {sum(checks.values())}"
        f"/{len(checks)} checks passed."
    )


    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
