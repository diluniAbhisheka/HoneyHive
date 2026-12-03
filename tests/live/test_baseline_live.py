
import json

from pathlib import Path
from datetime import datetime, timezone

from baseline.pipeline import run_baseline_pipeline


# ------------------------------------
# SAME SIMULATED CASE AS MULTI-AGENT
# ------------------------------------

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


REPO_ROOT = Path(__file__).resolve().parents[2]


def main():

    print("Starting single-agent baseline...\n")

    report = run_baseline_pipeline(case)

    print("\n--- EXECUTION LOG ---")

    print(json.dumps(
        report["execution_log"],
        indent=4,
        ensure_ascii=False
    ))

    print("\n--- FINAL BASELINE QA REPORT ---")

    print(json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    ))

    # --------------------------------
    # SAVE ACTUAL EXECUTION RESULTS
    # --------------------------------

    results_dir = REPO_ROOT / "evaluation_results"

    results_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    output_file = results_dir / (
        f"DEV-001_baseline_live_{timestamp}.json"
    )

    output_file.write_text(
        json.dumps(
            report,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\n--- EXECUTION SUMMARY ---")

    print(
        "Architecture:",
        report["architecture"]
    )

    print(
        "Model:",
        report["model"]
    )

    print(
        "Workflow status:",
        report["workflow_status"]
    )

    print(
        "Overall assessment:",
        report["overall_assessment"]
    )

    print(
        "Evidence validation:",
        report["evidence_validation_status"]
    )

    print(
        "Registered sources:",
        report["registered_source_count"]
    )

    print(
        "Total duration:",
        report["total_duration_seconds"],
        "seconds"
    )

    print(
        "Recheck count:",
        report["recheck_count"]
    )

    print(
        "Human review:",
        report["review_status"]
    )

    print(
        "Production release authorized:",
        report["production_release_authorized"]
    )

    print(
        "\nResults saved to:",
        output_file
    )


if __name__ == "__main__":

    main()
