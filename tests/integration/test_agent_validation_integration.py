"""Offline integration script for validating saved agent fixtures against source_index."""

import json
from pathlib import Path

from tools.case_evidence import build_evidence
from tools.source_index import build_source_index
from tools.agent_validation import validate_agent_output

REPO_ROOT = Path(__file__).resolve().parents[2]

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
    evidence = build_evidence(case)
    source_index = build_source_index(evidence)
    print("Registered sources:", len(source_index))

    fixtures = {
        "AGENT_1": "agent1_DEV-001.json",
        "AGENT_2": "agent2_DEV-001.json",
    }

    for agent_name, filename in fixtures.items():
        path = REPO_ROOT / "test_fixtures" / filename
        with path.open(encoding="utf-8") as file:
            agent_output = json.load(file)

        validation = validate_agent_output(agent_output, source_index)
        print(f"\n--- {agent_name} VALIDATION ---")
        print(json.dumps(validation, indent=4, ensure_ascii=False))

        assert validation["status"] not in (
            "VALIDATION_FAILED",
            "NOT_VALIDATED",
        ), f"{agent_name} validation did not complete"

    print("\nFIXTURE VALIDATION EXECUTION PASSED")


if __name__ == "__main__":
    main()
