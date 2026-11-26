"""Offline structural gold validation; never send gold to agents."""
import argparse
import json
from pathlib import Path
from collections import Counter
from tools.case_evidence import build_evidence
from tools.source_index import build_source_index

ROOT = Path(__file__).resolve().parent.parent

def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))

def main(split="development"):
    expected_count = (
        24 if split == "development" else 8
    )
    cases = load(
        f"data/cases/{split}_cases.json"
    )
    gold_path = (
        "data/gold/detailed_gold_answers_draft.json"
        if split == "development"
        else "data/gold/held_out_gold_answers_draft.json"
    )
    gold = load(gold_path)
    ids = [g["case_id"] for g in gold]
    errors = []
    if (
        len(cases) != expected_count
        or len(ids) != expected_count
        or len(set(ids)) != expected_count
        or set(ids) != {c["case_id"] for c in cases}
    ):
        errors.append(
            "Gold case count, uniqueness or coverage mismatch"
        )
    results = []
    for case in cases:
        cid = case['case_id']
        issues = []
        warnings = []
        def check(condition, message):
            if not condition:
                issues.append(message)
        try:
            g = next(x for x in gold if x['case_id'] == cid)
            e = build_evidence(case)
            index = build_source_index(e)
            allergens = {a['allergen_id'] for a in e['allergen_reference']}
            products = {p['product_id'] for p in e['products'] + e['shared_line_products']}
            affected = {r['product_id'] for r in e['recipes']}
            lines = {l['production_line_id'] for l in e['production_lines']}
            profiles = g['affected_products']
            labels = g['label_verifications']
            def coverage(rows, name):
                pids = [r['product_id'] for r in rows]
                check(set(pids) == affected and len(pids) == len(set(pids)), name + ' product coverage mismatch')
            def refs(row):
                check(bool(row['source_ids']), 'Empty source IDs')
                check(set(row['source_ids']) <= set(index), 'Unknown sources: ' + str(sorted(set(row['source_ids']) - set(index))))
            def aset(row, key, nullable=False):
                v = row[key]
                if v is None and nullable:
                    return None
                if not isinstance(v, list) or any(not isinstance(a, str) for a in v):
                    issues.append('Invalid allergen list: ' + key)
                    return None
                check(len(v) == len(set(v)) and set(v) <= allergens, 'Duplicate or unknown allergen: ' + key)
                return set(v)
            coverage(profiles, 'Profile')
            coverage(labels, 'Label')
            confirmed = {}
            for p in profiles:
                refs(p)
                old = aset(p, 'baseline_confirmed_allergen_ids')
                new = aset(p, 'confirmed_allergen_ids', True)
                precaution = aset(p, 'precautionary_allergen_ids', True)
                added = aset(p, 'newly_introduced_allergen_ids', True)
                removed = aset(p, 'removed_allergen_ids', True)
                confirmed[p['product_id']] = new
                if new is None:
                    check(bool(p['uncertainties']), 'Unknown profile without uncertainty')
                    check(added is None and removed is None, 'Definitive change for unknown profile')
                elif old is not None:
                    check(added == new - old and removed == old - new, 'Inconsistent allergen changes: ' + p['product_id'])
            for label in labels:
                refs(label)
                pid = label['product_id']
                draft = case['draft_labels'][pid]
                check(label['label_id'] == draft['label_id'], 'Wrong draft label ID')
                missing = aset(label, 'missing_allergen_ids', True)
                unsupported = aset(label, 'unsupported_allergen_ids', True)
                new = confirmed[pid]
                if new is None:
                    check(missing is None and unsupported is None and label['verification_status'] == 'INSUFFICIENT_EVIDENCE', 'Unknown profile label status mismatch')
                else:
                    declared = set(draft['declared_allergen_ids'])
                    check(missing == new - declared and unsupported == declared - new, 'Label group differences mismatch: ' + pid)
                    check(label['verification_status'] == ('MATCH' if new == declared else 'MISMATCH'), 'Label status mismatch: ' + pid)
            for risk in g['required_focal_cross_contact_risks']:
                refs(risk)
                check(risk['source_product_id'] is None or risk['source_product_id'] in products, 'Unknown risk source product')
                check(risk['potentially_affected_product_id'] in products, 'Unknown risk target product')
                check(risk['production_line_id'] in lines and risk['allergen_id'] in allergens, 'Unknown risk line or allergen')
                check(risk['status'] == 'POTENTIAL_NOT_CONFIRMED', 'Risk incorrectly confirmed')
            check(set(g['missing_evidence_expected']) == set(e['missing_evidence']), 'Collector gap mismatch')
            check(g['human_review_required'] is True and g['production_release_authorized'] is False, 'Unsafe review flags')
            if g['review_status'] == 'DRAFT_UNREVIEWED' or not g['reviewer']:
                warnings.append('Independent review pending')
            warnings.append('Focal cross-contact list is non-exhaustive; not a false-positive reference')
        except Exception as exc:
            issues.append(f'{type(exc).__name__}: {exc}')
        results.append({'case_id': cid, 'status': 'FAILED' if issues else 'STRUCTURAL_PASS', 'errors': issues, 'warnings': warnings})
        print(cid, results[-1]['status'], *issues, sep=' | ')
    summary = {'total_cases': len(cases), 'counts': dict(Counter(r['status'] for r in results)), 'dataset_errors': errors, 'api_calls': 0, 'semantic_review_completed': False, 'results': results}
    summary["dataset"] = split
    output_name = (
        "gold_validation.json"
        if split == "development"
        else "held_out_gold_validation.json"
    )
    out = ROOT / "evaluation_results" / output_name
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(summary['counts'], 'Dataset errors:', errors, '\nSaved:', out)
    if errors or any(r['errors'] for r in results):
        raise SystemExit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--split",
        choices=["development", "held_out"],
        default="development",
    )
    args = parser.parse_args()
    main(args.split)
