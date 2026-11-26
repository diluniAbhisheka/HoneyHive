
import argparse
import json
from collections import Counter
from pathlib import Path

from tools.case_evidence import build_evidence
from tools.source_index import build_source_index


ROOT = Path(__file__).resolve().parent.parent

CASE_FILE = ROOT / "data/cases/development_cases.json"
SCENARIO_FILE = ROOT / "data/scenarios/development.json"
RESULT_FILE = (
    ROOT / "evaluation_results/development_dataset_validation.json"
)
EXPECTED_COUNT = 24
DATASET_NAME = "development"

SUPPORTED_TRIGGERS = {
    "supplier_change",
    "substitution",
    "new_product",
    "label_review",
    "production_review"
}

FORBIDDEN_FIELDS = {
    "gold_answers",
    "expected_answers",
    "expected_disposition",
    "expected_issue_types",
    "expected_evidence_checks",
    "expected_confidence",
    "scoring_note",
    "category",
    "detailed_gold_answers"
}


def load_json(path):

    with path.open("r", encoding="utf-8") as file:

        return json.load(file)


def find_forbidden_fields(value, path="case"):

    issues = []

    if isinstance(value, dict):

        for key, item in value.items():

            current_path = f"{path}.{key}"

            if key in FORBIDDEN_FIELDS:

                issues.append(current_path)

            issues.extend(
                find_forbidden_fields(
                    item,
                    current_path
                )
            )

    elif isinstance(value, list):

        for index, item in enumerate(value):

            issues.extend(
                find_forbidden_fields(
                    item,
                    f"{path}[{index}]"
                )
            )

    return issues


def validate_case(case):

    case_id = case.get("case_id", "UNKNOWN")

    errors = []

    warnings = []

    result = {
        "case_id": case_id,
        "trigger_type": case.get("trigger_type"),
        "status": "PENDING",
        "errors": errors,
        "warnings": warnings
    }

    # ------------------------------------
    # BASIC CASE VALIDATION
    # ------------------------------------

    if not case.get("case_id"):

        errors.append("Case ID missing")

    if case.get("trigger_type") not in SUPPORTED_TRIGGERS:

        errors.append("Unsupported trigger type")

    leaked_fields = find_forbidden_fields(case)

    if leaked_fields:

        errors.append(
            f"Possible answer leakage: {leaked_fields}"
        )

    # ------------------------------------
    # BUILD ORIGINAL EVIDENCE
    # ------------------------------------

    try:

        evidence = build_evidence(case)

        source_index = build_source_index(evidence)

        result["registered_source_count"] = len(
            source_index
        )

        result["affected_product_ids"] = sorted({
            recipe["product_id"]
            for recipe in evidence["recipes"]
        })

        result["shared_line_product_ids"] = sorted({
            product["product_id"]
            for product in evidence["shared_line_products"]
        })

        result["document_ids"] = [
            document["document_id"]
            for document in evidence["specifications"]
        ]

        result["production_line_ids"] = [
            line["production_line_id"]
            for line in evidence["production_lines"]
        ]

        result["cleaning_record_ids"] = [
            record["cleaning_record_id"]
            for record in evidence["cleaning_records"]
        ]

        result["missing_evidence"] = evidence[
            "missing_evidence"
        ]

        # --------------------------------
        # REQUIRED EVIDENCE STRUCTURE
        # --------------------------------

        if not evidence["recipes"]:

            errors.append("No affected recipes collected")

        if not evidence["ingredients"]:

            errors.append("No ingredient records collected")

        if not evidence["products"]:

            errors.append("No product records collected")

        if not evidence["production_lines"]:

            errors.append("No production lines collected")

        if not source_index:

            errors.append("Source index is empty")

        # --------------------------------
        # SUBSTITUTION VALIDATION
        # --------------------------------

        if case["trigger_type"] == "substitution":

            if not evidence["proposed_recipes"]:

                errors.append(
                    "No proposed substitution recipe"
                )

        # --------------------------------
        # DRAFT LABEL VALIDATION
        # --------------------------------

        draft_product_ids = {
            label["product_id"]
            for label in evidence["labels"]
            if label.get("draft")
        }

        missing_labels = (
            set(result["affected_product_ids"])
            - draft_product_ids
        )

        for product_id in sorted(missing_labels):

            warnings.append(
                f"Missing draft label: {product_id}"
            )

        valid_allergen_ids = {
            allergen["allergen_id"]
            for allergen in evidence["allergen_reference"]
        }

        for product_id, label in case.get(
            "draft_labels", {}
        ).items():

            if label.get("product_id") != product_id:

                errors.append(
                    f"Draft label product mismatch: {product_id}"
                )

            invalid_ids = (
                set(label.get("declared_allergen_ids", []))
                - valid_allergen_ids
            )

            if invalid_ids:

                errors.append(
                    f"Unknown allergen IDs: {sorted(invalid_ids)}"
                )

        # --------------------------------
        # DOCUMENT INDEX VALIDATION
        # --------------------------------

        for document in evidence["specifications"]:

            document_id = document["document_id"]

            if document_id not in source_index:

                errors.append(
                    f"Document not indexed: {document_id}"
                )

        # --------------------------------
        # GOLD ISOLATION CHECK
        # --------------------------------

        evidence_leaks = find_forbidden_fields(
            evidence,
            "evidence"
        )

        if evidence_leaks:

            errors.append(
                f"Possible evidence leakage: {evidence_leaks}"
            )

        # --------------------------------
        # MISSING EVIDENCE
        # --------------------------------

        for gap in evidence["missing_evidence"]:

            if gap not in warnings:

                warnings.append(gap)

        # --------------------------------
        # MANDATORY HUMAN REVIEW
        # --------------------------------

        if evidence.get("review_status") != (
            "HUMAN_REVIEW_REQUIRED"
        ):

            errors.append(
                "Mandatory human review status missing"
            )

    except Exception as error:

        errors.append(
            f"{type(error).__name__}: {error}"
        )

    # ------------------------------------
    # FINAL CASE STATUS
    # ------------------------------------

    if errors:

        result["status"] = "FAILED"

    elif warnings:

        result["status"] = "PASS_WITH_WARNINGS"

    else:

        result["status"] = "PASS"

    return result


def main():

    cases = load_json(CASE_FILE)

    scenarios = load_json(SCENARIO_FILE)

    case_ids = [
        case["case_id"]
        for case in cases
    ]

    expected_ids = {
        scenario["scenario_id"]
        for scenario in scenarios
    }

    dataset_errors = []

    if len(cases) != EXPECTED_COUNT:

        dataset_errors.append(
            f"Expected {EXPECTED_COUNT} cases, "
            f"found {len(cases)}"
        )

    if len(case_ids) != len(set(case_ids)):

        dataset_errors.append("Duplicate case IDs")

    missing_ids = expected_ids - set(case_ids)

    unexpected_ids = set(case_ids) - expected_ids

    if missing_ids:

        dataset_errors.append(
            f"Missing scenario IDs: {sorted(missing_ids)}"
        )

    if unexpected_ids:

        dataset_errors.append(
            f"Unexpected scenario IDs: {sorted(unexpected_ids)}"
        )

    print("=" * 65)

    print(f"{DATASET_NAME.upper()} DATASET VALIDATION")

    print("=" * 65)

    print(f"{DATASET_NAME} cases: {len(cases)}")

    print(f"Expected scenario IDs: {len(expected_ids)}")

    results = []

    for case in cases:

        result = validate_case(case)

        results.append(result)

        print("\n" + "-" * 65)

        print(
            f"{result['case_id']} | "
            f"{result['trigger_type']} | "
            f"{result['status']}"
        )

        print(
            "Registered sources:",
            result.get("registered_source_count", 0)
        )

        print(
            "Affected products:",
            result.get("affected_product_ids", [])
        )

        for warning in result["warnings"]:

            print(f"WARNING: {warning}")

        for error in result["errors"]:

            print(f"ERROR: {error}")

    counts = Counter(
        result["status"]
        for result in results
    )

    trigger_counts = Counter(
        case["trigger_type"]
        for case in cases
    )

    summary = {
        "dataset": DATASET_NAME,
        "total_cases": len(cases),
        "passed": counts["PASS"],
        "passed_with_warnings": counts["PASS_WITH_WARNINGS"],
        "failed": counts["FAILED"],
        "dataset_errors": dataset_errors,
        "trigger_distribution": dict(trigger_counts),
        "api_calls": 0,
        "gold_answers_loaded": False,
        "results": results
    }

    RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with RESULT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\n" + "=" * 65)

    print("VALIDATION SUMMARY")

    print("=" * 65)

    print("Total cases:", len(cases))

    print("Passed:", counts["PASS"])

    print(
        "Passed with warnings:",
        counts["PASS_WITH_WARNINGS"]
    )

    print("Failed:", counts["FAILED"])

    print("Dataset errors:", dataset_errors)

    print("Trigger distribution:", dict(trigger_counts))

    print("API calls: 0")

    print("Gold answers loaded: False")

    print("Results saved to:", RESULT_FILE)

    if dataset_errors or counts["FAILED"]:

        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--split",
        choices=["development", "held_out"],
        default="development",
    )
    args = parser.parse_args()

    DATASET_NAME = args.split
    EXPECTED_COUNT = (
        24 if args.split == "development" else 8
    )
    CASE_FILE = (
        ROOT / f"data/cases/{args.split}_cases.json"
    )
    SCENARIO_FILE = (
        ROOT / f"data/scenarios/{args.split}.json"
    )
    RESULT_FILE = (
        ROOT
        / "evaluation_results"
        / f"{args.split}_dataset_validation.json"
    )
    main()
