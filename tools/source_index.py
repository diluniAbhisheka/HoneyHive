
from copy import deepcopy


def build_source_index(evidence):

    source_index = {}

    # ------------------------------------
    # HELPER: REGISTER A SOURCE
    # ------------------------------------

    def register(source_id, content):

        if not isinstance(source_id, str):
            return

        if not source_id.strip():
            return

        if source_id in source_index:

            if source_index[source_id] != content:

                raise ValueError(
                    f"Conflicting source ID: {source_id}"
                )

        else:

            source_index[source_id] = deepcopy(content)

    # ------------------------------------
    # STRUCTURED RECORDS
    # ------------------------------------

    record_types = {
    "ingredients": "ingredient_id",
    "suppliers": "supplier_id",
    "allergen_reference": "allergen_id",
    "recipes": "recipe_id",
    "shared_line_recipes": "recipe_id",
    "products": "product_id",
    "shared_line_products": "product_id",
    "production_lines": "production_line_id",
    "cleaning_records": "cleaning_record_id",
    "substitution_rules": "rule_id"
    }

    for collection, id_field in record_types.items():

        for record in evidence.get(collection, []):

            source_id = record.get(id_field)

            # New product recipes may not have recipe IDs.
            if collection == "recipes" and not source_id:

                product_id = record.get("product_id")

                if product_id:
                    source_id = f"RECIPE-{product_id}-PROPOSED"

            # Support alternative substitution ID fields.
            if collection == "substitution_rules" and not source_id:

                source_id = record.get("substitution_id")

            register(source_id, record)

    # ------------------------------------
    # PROPOSED RECIPES
    # ------------------------------------

    for recipe in evidence.get("proposed_recipes", []):

        recipe_id = recipe.get("recipe_id")
        product_id = recipe.get("product_id")

        if recipe_id:

            source_id = f"{recipe_id}-PROPOSED"

        elif product_id:

            source_id = f"RECIPE-{product_id}-PROPOSED"

        else:

            continue

        register(source_id, recipe)

    # ------------------------------------
    # SUPPLIER SPECIFICATIONS
    # ------------------------------------

    for document in evidence.get("specifications", []):

        register(
            document.get("document_id"),
            document.get("text", "")
        )

    # ------------------------------------
    # BASELINE AND DRAFT LABELS
    # ------------------------------------

    for label_group in evidence.get("labels", []):

        for role in ["baseline", "draft"]:

            label = label_group.get(role)

            if isinstance(label, dict):

                register(
                    label.get("label_id"),
                    label
                )

    return source_index
