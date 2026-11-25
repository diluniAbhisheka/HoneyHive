
EVIDENCE_REFERENCE_RULES = """

EVIDENCE REFERENCE REQUIREMENTS:

Use one of the following two reference formats.

FORMAT 1: TEXT DOCUMENT

{
    "source_id": "SPEC-001.txt",
    "excerpt": "Contains milk and hazelnuts."
}

Use an exact excerpt copied from the original document.
Do not paraphrase document quotations.


FORMAT 2: STRUCTURED RECORD

{
    "source_id": "RCP-002",
    "field": "ingredient_ids",
    "value": "ING-007",
    "operator": "contains"
}

For structured records, reference an actual field
and its original value.

Supported operators:

- equals: exact field value comparison.
- contains: membership in a list.

Example:

{
    "source_id": "CLN-001",
    "field": "verification_status",
    "value": "PASS",
    "operator": "equals"
}

These examples illustrate the format only.
Use actual IDs, field names and values from
the supplied evidence.

Do not mix text excerpts and structured fields
within the same evidence reference.

For unused optional fields, use null or omit them.

SOURCE IDENTIFIERS:

- Supplier specification: document_id.
- Ingredient: ingredient_id.
- Recipe: recipe_id.
- Product: product_id.
- Supplier: supplier_id.
- Production line: production_line_id.
- Cleaning record: cleaning_record_id.
- Product label: label_id.
- Allergen: allergen_id.
- Substitution rule: rule_id or substitution_id.

For a proposed substitution recipe, append
-PROPOSED to its original recipe_id.

For a new product recipe without a recipe_id,
use RECIPE-{product_id}-PROPOSED.

EVIDENCE COVERAGE:

- Supplier allergen findings must reference
  the original supplier specification.

- Product allergen findings should reference
  relevant recipe and ingredient records.

- Production line impacts must reference
  the relevant production line record.

- Cross-contact findings must reference
  the relevant production line and allergen evidence.

- Cleaning assessments must reference
  the relevant cleaning record.

- Label verification must reference the actual
  proposed label and supporting allergen evidence.

A valid reference must support the associated
finding, not merely identify a record.

If sufficient evidence is unavailable,
report the missing evidence explicitly.

Never invent a source, field, value or quotation.
"""
