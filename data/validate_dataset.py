import csv, json
from pathlib import Path

BASE = Path(__file__).resolve().parent
def load_json(p): return json.loads((BASE / p).read_text(encoding="utf-8"))
def load_csv(p):
    with (BASE / p).open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))

allergens = {x["allergen_id"] for x in load_json("reference/allergens.json")}
ingredients = load_csv("ingredients/ingredients.csv")
ingredient_ids = {x["ingredient_id"] for x in ingredients}
supplier_ids = {x["supplier_id"] for x in load_csv("suppliers/suppliers.csv")}
products = load_json("products/products.json")
product_ids = {x["product_id"] for x in products}
recipes = load_json("products/recipes.json")
scenarios = load_json("scenarios/all_scenarios.json")
gold = load_json("gold/gold_answers.json")

errors = []
for row in ingredients:
    if row["supplier_id"] not in supplier_ids: errors.append(f'Unknown supplier for {row["ingredient_id"]}')
    for aid in filter(None, row["declared_allergen_ids"].split(";")):
        if aid not in allergens: errors.append(f'Unknown allergen {aid} in {row["ingredient_id"]}')
for r in recipes:
    if r["product_id"] not in product_ids: errors.append(f'Unknown product in {r["recipe_id"]}')
    for iid in r["ingredient_ids"]:
        if iid not in ingredient_ids: errors.append(f'Unknown ingredient {iid} in {r["recipe_id"]}')
scenario_ids = {s["scenario_id"] for s in scenarios}
gold_ids = {g["scenario_id"] for g in gold}
if scenario_ids != gold_ids: errors.append("Scenario IDs and gold-answer IDs do not match")
if len(scenarios) != 32: errors.append(f"Expected 32 scenarios, found {len(scenarios)}")
if sum(s["split"] == "development" for s in scenarios) != 24: errors.append("Expected 24 development scenarios")
if sum(s["split"] == "held_out" for s in scenarios) != 8: errors.append("Expected 8 held-out scenarios")
if errors:
    print("VALIDATION FAILED")
    print("\\n".join("- " + e for e in errors))
    raise SystemExit(1)
print("VALIDATION PASSED")
print(f"{len(ingredients)} ingredients | {len(supplier_ids)} suppliers | {len(products)} products | {len(scenarios)} scenarios")
