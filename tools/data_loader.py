import json
import csv
from pathlib import Path

# Find the main project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


def load_json(relative_path):
    file_path = DATA_DIR / relative_path

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_csv(relative_path):
    file_path = DATA_DIR / relative_path

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_dataset(include_scenarios=True):

    dataset = {
        "allergens": load_json("reference/allergens.json"),
        "ingredients": load_csv("ingredients/ingredients.csv"),
        "suppliers": load_csv("suppliers/suppliers.csv"),
        "products": load_json("products/products.json"),
        "recipes": load_json("products/recipes.json"),
        "production_lines": load_json("production/production_lines.json"),
        "cleaning_records": load_json("production/cleaning_records.json"),
        "substitutions": load_csv("substitutions/substitution_rules.csv"),
    }

    if include_scenarios:
        dataset["scenarios"] = load_json("scenarios/all_scenarios.json")

    return dataset


if __name__ == "__main__":
    data = load_dataset()
    print("\nDATASET LOADED SUCCESSFULLY\n")
    for name, records in data.items():
        print(f"{name}: {len(records)} records")
