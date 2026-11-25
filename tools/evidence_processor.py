
from data_loader import load_dataset


def split_ids(value):
    """Convert semicolon-separated IDs into a list."""
    if isinstance(value, list):
        return value

    if not value:
        return []

    return [item.strip() for item in value.split(";") if item.strip()]


def process_ingredient_change(ingredient_id):

    data = load_dataset()

    # 1. Find the ingredient
    ingredient = next(
        (
            item for item in data["ingredients"]
            if item["ingredient_id"] == ingredient_id
        ),
        None
    )

    if ingredient is None:
        return {"error": f"Ingredient {ingredient_id} not found"}

    # 2. Find its supplier
    supplier = next(
        (
            item for item in data["suppliers"]
            if item["supplier_id"] == ingredient["supplier_id"]
        ),
        None
    )

    # 3. Find the allergens declared for this ingredient
    allergen_ids = split_ids(
        ingredient["declared_allergen_ids"]
    )

    allergens = [
        allergen for allergen in data["allergens"]
        if allergen["allergen_id"] in allergen_ids
    ]

    # 4. Find recipes that use this ingredient
    affected_recipes = [
        recipe for recipe in data["recipes"]
        if ingredient_id in recipe["ingredient_ids"]
    ]

    # 5. Find the affected products
    affected_products = []

    for recipe in affected_recipes:

        product = next(
            (
                item for item in data["products"]
                if item["product_id"] == recipe["product_id"]
            ),
            None
        )

        if product:
            affected_products.append(product)

    # 6. Find the production lines
    affected_line_ids = list({
        product["production_line_id"]
        for product in affected_products
    })

    affected_lines = [
        line for line in data["production_lines"]
        if line["production_line_id"] in affected_line_ids
    ]

    # 7. Find cleaning records for affected lines
    cleaning_records = [
        record for record in data["cleaning_records"]
        if record["line_id"] in affected_line_ids
    ]

    # 8. Prepare the evidence report
    report = {
        "ingredient": ingredient,
        "supplier": supplier,
        "declared_allergens": allergens,
        "affected_products": affected_products,
        "affected_recipes": affected_recipes,
        "affected_production_lines": affected_lines,
        "cleaning_records": cleaning_records
    }

    return report


if __name__ == "__main__":

    result = process_ingredient_change("ING-007")

    if "error" in result:
        print(result["error"])

    else:
        print("\n===== INGREDIENT CHANGE IMPACT REPORT =====")

        print("\nINGREDIENT:")
        print(result["ingredient"]["ingredient_name"])

        print("\nSUPPLIER:")
        print(
            result["supplier"]["supplier_name"]
            if result["supplier"]
            else "Supplier not found"
        )

        print("\nDECLARED ALLERGENS:")
        for allergen in result["declared_allergens"]:
            print("-", allergen["name"])

        print("\nAFFECTED PRODUCTS:")
        for product in result["affected_products"]:
            print("-", product["product_name"])

        print("\nAFFECTED PRODUCTION LINES:")
        for line in result["affected_production_lines"]:
            print("-", line["name"])

        print("\nCLEANING RECORDS:")
        for record in result["cleaning_records"]:
            print(
                record["cleaning_record_id"],
                "|",
                record["verification_status"]
            )
