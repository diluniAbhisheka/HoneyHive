
from tools.evidence_validator import validate_agent_evidence
from tools.evidence_coverage import validate_evidence_coverage


def validate_agent_output(agent_output, source_index):

    try:

        reference_validation = validate_agent_evidence(
            agent_output,
            source_index
        )

        coverage_validation = validate_evidence_coverage(
            agent_output,
            source_index
        )

        reference_status = reference_validation.get(
            "validation_status"
        )

        coverage_status = coverage_validation.get(
            "coverage_status"
        )

        if agent_output.get("execution_status") != "SUCCESS":

            status = "NOT_VALIDATED"

        elif (
            reference_status == "ISSUES_FOUND"
            or coverage_status == "COVERAGE_GAPS_FOUND"
        ):

            status = "ISSUES_FOUND"

        elif reference_status != "REFERENCES_VALID":

            status = "INSUFFICIENT_REFERENCES"

        elif coverage_status == "NO_APPLICABLE_CHECKS":

            status = "LIMITED_COVERAGE"

        elif coverage_status == "COVERAGE_CHECKS_PASSED":

            status = "CHECKS_PASSED"

        else:

            status = "VALIDATION_INCOMPLETE"

        return {
            "status": status,
            "reference_validation": reference_validation,
            "coverage_validation": coverage_validation,
            "review_status": "HUMAN_REVIEW_REQUIRED"
        }

    except Exception as error:

        return {
            "status": "VALIDATION_FAILED",
            "error": str(error),
            "review_status": "HUMAN_REVIEW_REQUIRED"
        }
