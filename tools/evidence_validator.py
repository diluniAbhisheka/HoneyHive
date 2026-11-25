
import re
import json


# ------------------------------------
# NORMALIZE TEXT
# ------------------------------------

def normalize_text(value):

    if not isinstance(value, str):
        value = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True
        )

    value = value.casefold()

    value = re.sub(r"\s+", " ", value)

    return value.strip()


# ------------------------------------
# STRICT VALUE COMPARISON
# ------------------------------------

def values_equal(actual, expected):

    # Prevent Python from treating True and 1
    # or False and 0 as equivalent.
    if type(actual) is not type(expected):
        return False

    return actual == expected


# ------------------------------------
# VALIDATE STRUCTURED EVIDENCE
# ------------------------------------

def validate_structured_reference(reference, source):

    field = reference.get("field")
    operator = reference.get("operator")
    value = reference.get("value")

    if not isinstance(source, dict):
        return "SOURCE_TYPE_MISMATCH"

    if not isinstance(field, str) or not field.strip():
        return "MISSING_FIELD"

    if field not in source:
        return "UNKNOWN_FIELD"

    if operator not in ("equals", "contains"):
        return "INVALID_OPERATOR"

    if value is None:
        return "MISSING_VALUE"

    actual_value = source[field]

    # Exact field comparison
    if operator == "equals":

        if values_equal(actual_value, value):
            return "VALID"

        return "VALUE_MISMATCH"

    # Membership in a structured list
    if operator == "contains":

        if not isinstance(actual_value, list):
            return "OPERATOR_TYPE_MISMATCH"

        if any(
            values_equal(item, value)
            for item in actual_value
        ):
            return "VALID"

        return "VALUE_MISMATCH"


# ------------------------------------
# VALIDATE A SINGLE REFERENCE
# ------------------------------------

def validate_reference(reference, source_index):

    source_id = reference.get("source_id")
    excerpt = reference.get("excerpt")

    result = {
        "source_id": source_id,
        "excerpt": excerpt,
        "field": reference.get("field"),
        "value": reference.get("value"),
        "operator": reference.get("operator")
    }

    if not isinstance(source_id, str) or not source_id.strip():
        result["status"] = "MISSING_SOURCE_ID"
        return result

    # Check whether source exists
    if source_id not in source_index:
        result["status"] = "UNKNOWN_SOURCE"
        return result

    source = source_index[source_id]

    # Determine reference format
    structured = any(
        reference.get(key) is not None
        for key in ["field", "value", "operator"]
    )

    # Reject ambiguous mixed references
    if structured and excerpt is not None:
        result["status"] = "AMBIGUOUS_REFERENCE"
        return result

    # --------------------------------
    # STRUCTURED REFERENCE
    # --------------------------------
    if structured:
        result["reference_type"] = "STRUCTURED"
        result["status"] = validate_structured_reference(
            reference,
            source
        )
        return result

    # --------------------------------
    # TEXT REFERENCE
    # --------------------------------
    result["reference_type"] = "TEXT"

    if not isinstance(excerpt, str) or not excerpt.strip():
        result["status"] = "EMPTY_EXCERPT"
        return result

    original_text = normalize_text(source)
    quoted_text = normalize_text(excerpt)

    if quoted_text in original_text:
        result["status"] = "VALID"
    else:
        result["status"] = "EXCERPT_NOT_FOUND"

    return result


# ------------------------------------
# FIND EVIDENCE REFERENCES
# ------------------------------------

def collect_references(data, path="result"):

    references = []

    if isinstance(data, dict):

        if "evidence" in data:

            evidence = data["evidence"]

            if isinstance(evidence, list):

                if not evidence:

                    references.append({
                        "path": path,
                        "reference": {},
                        "empty_evidence": True
                    })

                else:

                    for reference in evidence:

                        references.append({
                            "path": path,
                            "reference": reference,
                            "empty_evidence": False
                        })

        for key, value in data.items():

            if key != "evidence":

                references.extend(
                    collect_references(
                        value,
                        f"{path}.{key}"
                    )
                )

    elif isinstance(data, list):

        for index, item in enumerate(data):

            references.extend(
                collect_references(
                    item,
                    f"{path}[{index}]"
                )
            )

    return references


# ------------------------------------
# VALIDATE AGENT OUTPUT
# ------------------------------------

def validate_agent_evidence(agent_output, source_index):

    if agent_output.get("execution_status") != "SUCCESS":

        return {
            "validation_status": "NOT_VALIDATED",
            "reason": "Agent execution incomplete."
        }

    findings = agent_output.get("result", {})

    references = collect_references(findings)

    validation_results = []

    for item in references:

        if item["empty_evidence"]:

            result = {
                "status": "MISSING_EVIDENCE"
            }

        elif not isinstance(item["reference"], dict):

            result = {
                "status": "INVALID_REFERENCE"
            }

        else:

            result = validate_reference(
                item["reference"],
                source_index
            )

        result["path"] = item["path"]

        validation_results.append(result)

    valid_count = sum(
        result["status"] == "VALID"
        for result in validation_results
    )

    flagged_count = (
        len(validation_results) - valid_count
    )

    if not validation_results:

        status = "NO_REFERENCES"

    elif flagged_count > 0:

        status = "ISSUES_FOUND"

    else:

        status = "REFERENCES_VALID"

    return {
        "validation_status": status,

        "total_references": len(validation_results),

        "valid_references": valid_count,

        "flagged_references": flagged_count,

        "details": validation_results,

        "review_status": "HUMAN_REVIEW_REQUIRED"
    }
