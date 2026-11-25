
from tools.evidence_validator import validate_reference


def validate_evidence_coverage(agent_output, source_index):

    if agent_output.get("execution_status") != "SUCCESS":

        return {
            "coverage_status": "NOT_VALIDATED",
            "issues": []
        }

    findings = agent_output.get("result", {})

    issues = []
    checks = 0

    def check_required_sources(
        finding,
        required_sources,
        path
    ):

        nonlocal checks

        valid_sources = set()

        for reference in finding.get("evidence", []):

            validation = validate_reference(
                reference,
                source_index
            )

            if validation["status"] == "VALID":

                valid_sources.add(
                    reference["source_id"]
                )

        for source_id in required_sources:

            if not source_id:
                continue

            checks += 1

            if source_id not in valid_sources:

                issues.append({
                    "path": path,
                    "status": "REQUIRED_SOURCE_MISSING",
                    "required_source_id": source_id
                })

    # --------------------------------
    # AGENT 1: SPECIFICATION FINDINGS
    # --------------------------------

    for index, specification in enumerate(
        findings.get("specification_analyses", [])
    ):

        document_id = specification.get("document_id")

        for allergen_index, allergen in enumerate(
            specification.get("allergens", [])
        ):

            check_required_sources(
                allergen,
                [document_id],
                f"specification_analyses[{index}]"
                f".allergens[{allergen_index}]"
            )

    # --------------------------------
    # AGENT 2: PRODUCTION LINE IMPACT
    # --------------------------------

    for index, impact in enumerate(
        findings.get("production_line_impacts", [])
    ):

        check_required_sources(
            impact,
            [impact.get("production_line_id")],
            f"production_line_impacts[{index}]"
        )

    # --------------------------------
    # AGENT 2: CROSS-CONTACT RISKS
    # --------------------------------

    for index, risk in enumerate(
        findings.get("cross_contact_risks", [])
    ):

        check_required_sources(
            risk,
            [risk.get("production_line_id")],
            f"cross_contact_risks[{index}]"
        )

    # --------------------------------
    # AGENT 2: CLEANING ASSESSMENTS
    # --------------------------------

    for index, assessment in enumerate(
        findings.get("cleaning_assessments", [])
    ):

        check_required_sources(
            assessment,
            [assessment.get("cleaning_record_id")],
            f"cleaning_assessments[{index}]"
        )

    # --------------------------------
    # AGENT 3: LABEL VERIFICATIONS
    # --------------------------------

    for index, verification in enumerate(
        findings.get("label_verifications", [])
    ):

        check_required_sources(
            verification,
            [verification.get("label_id")],
            f"label_verifications[{index}]"
        )

    # --------------------------------
    # FINAL COVERAGE RESULT
    # --------------------------------

    if checks == 0:

        status = "NO_APPLICABLE_CHECKS"

    elif issues:

        status = "COVERAGE_GAPS_FOUND"

    else:

        status = "COVERAGE_CHECKS_PASSED"

    return {
        "coverage_status": status,
        "total_checks": checks,
        "passed_checks": checks - len(issues),
        "failed_checks": len(issues),
        "issues": issues,
        "review_status": "HUMAN_REVIEW_REQUIRED"
    }
