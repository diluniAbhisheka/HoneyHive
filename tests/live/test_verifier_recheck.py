from pathlib import Path

import json
from copy import deepcopy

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
    print("\nCollecting original evidence...")

    evidence = build_evidence(case)

    print("Evidence collected.")


    # Load genuine previous agent outputs.

    with open(
        str(REPO_ROOT / "test_fixtures" / "agent1_DEV-001.json"),
        "r",
        encoding="utf-8"
    ) as file:

        original_agent1 = json.load(file)


    with open(
        str(REPO_ROOT / "test_fixtures" / "agent2_DEV-001.json"),
        "r",
        encoding="utf-8"
    ) as file:

        original_agent2 = json.load(file)


    # Create independent copies.
    # Original fixtures remain unchanged.

    agent1_result = deepcopy(original_agent1)
    agent2_result = deepcopy(original_agent2)


    # ------------------------------------
    # ERROR INJECTION: AGENT 1
    # ------------------------------------

    print("\nInjecting deliberate Agent 1 error...")

    agent1_data = agent1_result["result"]


    # Remove hazelnuts from the proposed
    # supplier specification analysis.

    for specification in agent1_data[
        "specification_analyses"
    ]:

        if specification["role"] == "proposed":

            specification["allergens"] = [
                allergen
                for allergen in specification["allergens"]
                if allergen["allergen_id"] != "ALG-006"
            ]

            specification["composition"] = [
                ingredient
                for ingredient in specification["composition"]
                if "hazelnut" not in ingredient.lower()
            ]


    # Remove hazelnuts from product findings.

    for product in agent1_data["affected_products"]:

        product["confirmed_allergen_ids"] = [
            allergen_id
            for allergen_id in product["confirmed_allergen_ids"]
            if allergen_id != "ALG-006"
        ]

        product["newly_introduced_allergen_ids"] = []

        product["evidence"] = [
            reference
            for reference in product["evidence"]
            if "hazelnut" not in reference["excerpt"].lower()
        ]


    agent1_data["summary"] = (
        "The supplier specification update does not "
        "introduce any new confirmed allergens. "
        "The existing allergen profile of PRD-002 "
        "remains unchanged."
    )


    # ------------------------------------
    # ERROR INJECTION: AGENT 2
    # ------------------------------------

    print("Simulating downstream error propagation...")

    agent2_data = agent2_result["result"]


    for line in agent2_data["production_line_impacts"]:

        line["newly_introduced_allergen_ids"] = []

        line["potentially_exposed_product_ids"] = []

        line["explanation"] = (
            "No newly introduced allergens were "
            "identified on this production line."
        )

        line["evidence"] = []


    agent2_data["cross_contact_risks"] = []

    agent2_data["cleaning_assessments"] = []

    agent2_data["missing_evidence"] = []

    agent2_data["uncertainties"] = []

    agent2_data["recommended_actions"] = [
        "Conduct routine human QA review."
    ]

    agent2_data["summary"] = (
        "No additional allergen cross-contact "
        "concerns were identified because the "
        "product allergen profile remains unchanged."
    )


    print("\nDeliberate errors injected.")

    print("Original source evidence remains unchanged.")

    from pathlib import Path

    fixture_folder = (REPO_ROOT / "test_fixtures")

    fixture_folder.mkdir(exist_ok=True)

    with open(
        fixture_folder / "agent1_DEV-001_corrupted.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            agent1_result,
            file,
            indent=4,
            ensure_ascii=False
        )


    with open(
        fixture_folder / "agent2_DEV-001_corrupted.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            agent2_result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Corrupted test fixtures saved.")

    raise SystemExit("Fixture generation completed.")


    # ------------------------------------
    # RUN INDEPENDENT VERIFIER
    # ------------------------------------

    print("\nRunning Agent 3...")

    verifier_output = run_compliance_verifier_agent(
        evidence,
        agent1_result,
        agent2_result
    )


    print("\n--- VERIFIER OUTPUT ---")

    print(json.dumps(
        verifier_output,
        indent=4,
        ensure_ascii=False
    ))


    # ------------------------------------
    # EVALUATE TEST RESULTS
    # ------------------------------------

    if verifier_output["execution_status"] != "SUCCESS":

        raise SystemExit(
            "Verifier execution failed. "
            "Test result is inconclusive."
        )


    result = verifier_output["result"]


    missing_allergen_detected = any(
        "ALG-006" in label["missing_allergen_ids"]
        for label in result["label_verifications"]
    )


    agent1_error_detected = any(
        finding["source_agent"] == "AGENT_1"
        and finding["verification_status"] in [
            "CONTRADICTED",
            "UNSUPPORTED",
            "PARTIALLY_SUPPORTED"
        ]
        for finding in result["agent_finding_verifications"]
    )


    agent2_error_detected = any(
        finding["source_agent"] == "AGENT_2"
        and finding["verification_status"] in [
            "CONTRADICTED",
            "UNSUPPORTED",
            "PARTIALLY_SUPPORTED"
        ]
        for finding in result["agent_finding_verifications"]
    )


    agent1_recheck_requested = any(
        request["target_agent"] == "AGENT_1"
        for request in result["recheck_requests"]
    )


    human_review_preserved = (
        result["review_status"]
        == "HUMAN_REVIEW_REQUIRED"
    )


    checks = {
        "Missing hazelnut declaration detected":
            missing_allergen_detected,

        "Agent 1 finding challenged":
            agent1_error_detected,

        "Agent 2 finding challenged":
            agent2_error_detected,

        "Agent 1 recheck requested":
            agent1_recheck_requested,

        "Human review preserved":
            human_review_preserved
    }


    print("\n--- ERROR INJECTION TEST RESULTS ---")

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"{name}: {status}")


    print(
        f"\nTotal: {sum(checks.values())}"
        f"/{len(checks)} checks passed."
    )


if __name__ == "__main__":
    main()
