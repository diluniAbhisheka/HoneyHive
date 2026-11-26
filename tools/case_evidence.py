
"""Collect source evidence without making allergen or release decisions."""

from copy import deepcopy
from pathlib import Path

from .data_loader import load_dataset, DATA_DIR, load_json


def build_evidence(case):

    data = load_dataset(include_scenarios=False)

    gaps = []

    trigger = case.get("trigger_type")

    supported_triggers = (
        "supplier_change",
        "substitution",
        "new_product",
        "label_review",
        "production_review"
    )

    if trigger not in supported_triggers:
        gaps.append("Explicit supported trigger_type required")

    # ------------------------------------
    # RECORD LOOKUP HELPERS
    # ------------------------------------

    def find(table, key, value):

        return next(
            (
                r for r in data[table]
                if r.get(key) == value
            ),
            None
        )

    def required(table, key, value):

        row = find(table, key, value)

        if row is None:
            gaps.append(
                f"Missing {table} record: {value}"
            )

        return row

    # ------------------------------------
    # CASE INFORMATION
    # ------------------------------------

    changed = case.get("ingredient_id")
    substitute = case.get("substitute_id")
    product_id = case.get("product_id")

    if trigger in ("supplier_change", "substitution"):
        required(
            "ingredients",
            "ingredient_id",
            changed
        )

    if trigger == "substitution":
        required(
            "ingredients",
            "ingredient_id",
            substitute
        )

    # ------------------------------------
    # AFFECTED RECIPES
    # ------------------------------------

    if trigger == "supplier_change":

        recipes = [
            r for r in data["recipes"]
            if changed in r["ingredient_ids"]
        ]

        if not recipes:
            gaps.append(
                "No affected baseline recipes found"
            )

    elif trigger == "new_product":

        recipes = []

        if not product_id or not case.get(
            "recipe_ingredient_ids"
        ):

            gaps.append(
                "New product ID and proposed recipe required"
            )

        else:

            recipes = [{
                "product_id": product_id,
                "ingredient_ids":
                    case["recipe_ingredient_ids"],
                "status": "PROPOSED"
            }]

    else:

        recipes = [
            r for r in data["recipes"]
            if r["product_id"] == product_id
        ]

        if not recipes:
            gaps.append(
                "Target product recipe missing"
            )

    # ------------------------------------
    # PROPOSED SUBSTITUTION RECIPES
    # ------------------------------------

    proposed = []

    if trigger == "substitution":

        for recipe in recipes:

            if changed not in recipe["ingredient_ids"]:

                gaps.append(
                    "Original ingredient not in target recipe"
                )

            else:

                proposed.append({

                    **recipe,

                    "ingredient_ids": [
                        substitute if x == changed else x
                        for x in recipe["ingredient_ids"]
                    ],

                    "status": "PROPOSED"
                })

    # ------------------------------------
    # PRODUCTS, LABELS AND PRODUCTION LINES
    # ------------------------------------

    products = []
    labels = []
    lines = []

    for pid in sorted({
        r["product_id"] for r in recipes
    }):

        product = find(
            "products",
            "product_id",
            pid
        )

        if product:
            products.append(product)

        elif trigger == "new_product":

            products.append({
                "product_id": pid,
                "product_name":
                    case.get("product_name", pid),
                "production_line_id":
                    case.get("production_line_id"),
                "status": "PROPOSED"
            })

        else:

            gaps.append(
                f"Missing products record: {pid}"
            )

        line_id = (
            case.get("production_line_id")
            if trigger == "new_product"
            else (product or {}).get("production_line_id")
        )

        line = required(
            "production_lines",
            "production_line_id",
            line_id
        )

        if line and line not in lines:
            lines.append(line)

        draft = case.get(
            "draft_labels", {}
        ).get(pid)

        if draft is None:

            gaps.append(
                f"Proposed draft label missing: {pid}"
            )

        else:

            labels.append({
                "product_id": pid,
                "draft": draft
            })

        if product:

            try:

                baseline = load_json(
                    f"products/draft_labels/"
                    f"{product['baseline_label_id']}.json"
                )

                labels.append({
                    "product_id": pid,
                    "baseline": baseline
                })

            except (FileNotFoundError, KeyError):

                gaps.append(
                    f"Baseline label missing: {pid}"
                )

    # ------------------------------------
    # CASE-SPECIFIC PRODUCTION LINE RECORDS
    # ------------------------------------

    line_overrides = case.get(
        "production_line_overrides", []
    )

    for override in line_overrides:

        override_id = override.get(
            "production_line_id"
        )

        matched = False

        for index, line in enumerate(lines):

            if line["production_line_id"] == override_id:

                lines[index] = {
                    **line,
                    **deepcopy(override)
                }

                matched = True
                break

        if not matched:

            gaps.append(
                f"Unmatched production line override: "
                f"{override_id}"
            )

    line_ids = {
        line["production_line_id"]
        for line in lines
    }

    # ------------------------------------
    # SHARED-LINE PRODUCTS AND RECIPES
    # ------------------------------------

    affected_product_ids = {
        r["product_id"] for r in recipes
    }

    shared_line_products = [

        product

        for product in data["products"]

        if product.get("production_line_id") in line_ids

        and product["product_id"]
        not in affected_product_ids
    ]

    shared_product_ids = {
        product["product_id"]
        for product in shared_line_products
    }

    shared_line_recipes = [

        recipe

        for recipe in data["recipes"]

        if recipe["product_id"]
        in shared_product_ids
    ]

    available_shared_recipes = {
        recipe["product_id"]
        for recipe in shared_line_recipes
    }

    for pid in sorted(
        shared_product_ids - available_shared_recipes
    ):

        gaps.append(
            f"Shared-line recipe missing: {pid}"
        )

    # ------------------------------------
    # INGREDIENT AND SUPPLIER RECORDS
    # ------------------------------------

    all_recipes = (
        recipes
        + proposed
        + shared_line_recipes
    )

    ids = {

        ingredient_id

        for recipe in all_recipes

        for ingredient_id in recipe["ingredient_ids"]
    }

    ids.update(
        x for x in (changed, substitute) if x
    )

    ingredients = [

        record

        for ingredient_id in sorted(ids)

        if (
            record := required(
                "ingredients",
                "ingredient_id",
                ingredient_id
            )
        ) is not None
    ]

    suppliers = [

        record

        for supplier_id in sorted({
            i["supplier_id"]
            for i in ingredients
        })

        if (
            record := required(
                "suppliers",
                "supplier_id",
                supplier_id
            )
        ) is not None
    ]

    # ------------------------------------
    # CLEANING RECORDS
    # ------------------------------------

    if "cleaning_records_override" in case:

        cleaning = [

            deepcopy(record)

            for record in case[
                "cleaning_records_override"
            ]

            if record.get("line_id") in line_ids
        ]

    else:

        cleaning = [

            record

            for record in data["cleaning_records"]

            if record.get("line_id") in line_ids
        ]

    for line_id in sorted(line_ids):

        if not any(
            record.get("line_id") == line_id
            for record in cleaning
        ):

            gaps.append(
                f"No cleaning records available: {line_id}"
            )

    # ------------------------------------
    # SUPPLIER DOCUMENT EXTRACTION
    # ------------------------------------

    docs = []

    def read_spec(filename, role):

        if (
            not isinstance(filename, str)
            or not filename
            or Path(filename).name != filename
            or "/" in filename
            or "\\" in filename
        ):

            gaps.append(
                f"Missing or unsupported {role} specification"
            )

            return

        extension = Path(filename).suffix.lower()

        if extension not in (".txt", ".pdf"):

            gaps.append(
                f"Missing or unsupported {role} specification"
            )

            return

        path = (
            DATA_DIR
            / "suppliers/specifications"
            / filename
        )

        if not path.is_file():

            gaps.append(
                f"Specification not found: {filename}"
            )

            return

        try:

            if extension == ".txt":

                text = path.read_text(
                    encoding="utf-8"
                )

            else:

                import pymupdf

                with pymupdf.open(path) as document:

                    text = "\n\n".join(
                        page.get_text()
                        for page in document
                    )

            if not text.strip():

                gaps.append(
                    f"No extractable text: {filename}"
                )

                return

            docs.append({

                "document_id": filename,

                "role": role,

                "text": text
            })

        except Exception as error:

            gaps.append(
                f"Document extraction failed: "
                f"{filename} ({type(error).__name__})"
            )

    # ------------------------------------
    # UPLOADED DOCUMENTS
    # ------------------------------------

    uploaded_roles = set()
    uploaded_ids = set()

    allowed_roles = {
        "previous",
        "proposed",
        "supporting",
        "source_language",
        "translated",
        "substitute_specification",
    }

    for index, document in enumerate(
        case.get("uploaded_documents", []),
        start=1
    ):

        if not isinstance(document, dict):
            gaps.append("Invalid uploaded document record")
            continue

        filename = document.get("document_id")
        role = document.get("role", "supporting")
        text = document.get("text")

        if (
            not isinstance(filename, str)
            or not filename
            or "/" in filename
            or "\\" in filename
            or Path(filename).suffix.lower()
                not in (".txt", ".pdf")
        ):
            gaps.append("Invalid uploaded document filename")
            continue

        if role not in allowed_roles:
            gaps.append(
                f"Unsupported uploaded document role: {role}"
            )
            continue

        if not isinstance(text, str) or not text.strip():
            gaps.append(
                f"No extractable text: {filename}"
            )
            continue

        if len(text.encode("utf-8")) > 5 * 1024 * 1024:
            gaps.append(
                f"Uploaded document text too large: {filename}"
            )
            continue

        document_id = (
            f"UPLOAD-{index:03d}-{filename}"
        )

        docs.append({
            "document_id": document_id,
            "original_filename": filename,
            "role": role,
            "text": text,
            "source_type": "USER_UPLOAD"
        })

        uploaded_roles.add(role)
        uploaded_ids.add(document_id)

    # ------------------------------------
    # PREVIOUS AND PROPOSED SPECIFICATIONS
    # ------------------------------------

    if trigger == "supplier_change":

        if "previous" not in uploaded_roles:
            read_spec(
                case.get("old_specification"),
                "previous"
            )

        if "proposed" not in uploaded_roles:
            read_spec(
                case.get("new_specification"),
                "proposed"
            )

    # Existing repository document format.

    for filename in case.get(
        "input_document_ids", []
    ):
        read_spec(filename, "supporting")

    # Role-aware repository supporting documents.

    for document in case.get(
        "supporting_documents", []
    ):

        if not isinstance(document, dict):
            gaps.append(
                "Invalid supporting document record"
            )
            continue

        read_spec(
            document.get("document_id"),
            document.get("role", "supporting")
        )

    # ------------------------------------
    # SUBSTITUTION RULES
    # ------------------------------------

    rules = [

        rule

        for rule in data["substitutions"]

        if rule["from_ingredient_id"] == changed

        and rule["to_ingredient_id"] == substitute

    ] if trigger == "substitution" else []

    if trigger == "substitution" and not rules:

        gaps.append(
            "No matching substitution rule"
        )

    # ------------------------------------
    # FINAL EVIDENCE PACKAGE
    # ------------------------------------

    return {

        "case": deepcopy(case),

        "ingredients": ingredients,

        "suppliers": suppliers,

        "allergen_reference": data["allergens"],

        "recipes": recipes,

        "proposed_recipes": proposed,

        "shared_line_recipes": shared_line_recipes,

        "products": products,

        "shared_line_products": shared_line_products,

        "labels": labels,

        "production_lines": lines,

        "cleaning_records": cleaning,

        "specifications": docs,

        "substitution_rules": rules,

        "missing_evidence": list(
            dict.fromkeys(gaps)
        ),

        "review_status": "HUMAN_REVIEW_REQUIRED"
    }
