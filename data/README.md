# Biscuit Manufacturer Allergen & Label Verification — Starter Dataset

## What this is
A starter dataset for prototyping and benchmarking a QA workflow that reviews supplier specification changes, recipe substitutions, label mismatches and production cross-contact evidence.

**All records in this package are fictional and simulated.** Supplier names, products, ingredients, specifications, labels, production lines, cleaning records and scenarios do not represent real companies or approved products.

## Important safety and regulatory limitation
This is an engineering/demo dataset, not a legally authoritative allergen list or food-safety reference. Allergen categories and example declarations are illustrative. Before any real-world use, obtain current, jurisdiction-specific legal requirements and approved supplier specifications, and have a qualified food-safety/regulatory professional review the system. Do not use this dataset to approve products for sale.

## Folder guide
- `reference/allergens.json` — illustrative allergen categories and aliases.
- `ingredients/ingredients.csv` — 20 simulated ingredients and their baseline allergen IDs.
- `suppliers/suppliers.csv` — 8 fictional suppliers.
- `suppliers/specifications/` — sample synthetic supplier specification text files.
- `products/products.json` and `products/recipes.json` — 5 products and their recipes.
- `products/draft_labels/` — baseline draft label JSON files.
- `production/` — 2 simulated lines and cleaning records.
- `substitutions/substitution_rules.csv` — 6 example substitution rules.
- `scenarios/` — 32 scenarios: 24 development and 8 held-out (one per category).
- `gold/gold_answers.json` — expected benchmark targets. Keep this folder inaccessible to agents during runs.
- `sources/source_registry.csv` — provenance and limitations.

## Recommended evaluation setup
1. Load only reference, ingredients, suppliers, specifications, products, production records, substitutions and the active scenario into the agent workflow.
2. Keep `gold/gold_answers.json` outside the agent's retrieval path.
3. Run the single-agent baseline and the three-agent workflow on the same scenarios and evidence.
4. Compare issue detection, missed critical allergen issues, false alerts, unsupported claims, evidence requests and review time.
5. Report development and held-out results separately. Do not tune prompts using held-out cases.
6. Have a human reviewer adjudicate ambiguous or disputed outcomes.

## Data conventions
- IDs are stable keys (`ING-001`, `SUP-001`, etc.).
- `ALG-xxx` values refer to `reference/allergens.json`.
- Empty allergen IDs mean none are declared in this simulated baseline, not proof that an ingredient is universally allergen-free.
- Missing cleaning verification means evidence is unavailable; it does not prove contamination.
- The `Harvest Oat` example intentionally flags gluten/cereal classification as requiring verification rather than asserting a legal conclusion.

## Suggested next implementation step
Create a loader that reads these files, validates references, and builds a per-scenario evidence bundle. Add realistic document variation and scenario-specific input documents before claiming benchmark performance.
