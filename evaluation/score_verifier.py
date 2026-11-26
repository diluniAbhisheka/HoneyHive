"""Supplementary offline scoring; preserves original benchmark summary."""
import argparse, hashlib, json
from .score_benchmark import ROOT, ARCH, read, result, ratio


def profiles(row, gold):
    report = row['report']
    labels = {(p['product_id'], p['label_id']): p for p in report.get('label_verifications', [])}
    upstream = result(report, 'agent1_output') if row['architecture'] == 'MULTI_AGENT' else report
    initial = {p['product_id']: set(p.get('confirmed_allergen_ids') or []) for p in upstream.get('affected_products', [])}
    counts = dict(tp=0, fp=0, fn=0, profiles=0, exact=0, upstream_misses=0, recovered=0, newly_missed=0)
    for p in gold['affected_products']:
        if p['confirmed_allergen_ids'] is None:
            continue
        pid = p['product_id']
        expected = set(p['confirmed_allergen_ids'])
        keys = [(x['product_id'], x['label_id']) for x in gold['label_verifications'] if x['product_id'] == pid]
        if len(keys) != 1:
            raise ValueError(f'Expected one reference label for {pid}')
        label = labels.get(keys[0], {})
        actual = set(label.get('expected_confirmed_allergen_ids') or [])
        before = initial.get(pid, set())
        counts['tp'] += len(expected & actual)
        counts['fp'] += len(actual - expected)
        counts['fn'] += len(expected - actual)
        counts['profiles'] += 1
        counts['exact'] += int('expected_confirmed_allergen_ids' in label and label['expected_confirmed_allergen_ids'] is not None and expected == actual)
        counts['upstream_misses'] += len(expected - before)
        counts['recovered'] += len((expected - before) & actual)
        counts['newly_missed'] += len((expected & before) - actual)
    return counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-name', required=True)
    args = parser.parse_args()
    directory = ROOT / 'evaluation_results' / 'benchmark_runs' / args.run_name
    raw = read(directory / 'raw_results.json')
    manifest = raw['metadata']
    gold_path = ROOT / 'data/gold' / ('held_out_gold_answers_draft.json' if manifest['split'] == 'held_out' else 'detailed_gold_answers_draft.json')
    if hashlib.sha256(gold_path.read_bytes()).hexdigest() != manifest['fingerprints'].get(gold_path.relative_to(ROOT).as_posix()):
        raise SystemExit('Reference fingerprint mismatch')
    gold = {g['case_id']: g for g in read(gold_path)}
    rows = raw['results']
    expected = {(c,a) for c in manifest['case_ids'] for a in ARCH}
    actual = [(r['case_id'],r['architecture']) for r in rows]
    if len(actual) != len(expected) or set(actual) != expected:
        raise SystemExit('Incomplete or duplicate execution records')
    paired = set.intersection(*[{r['case_id'] for r in rows if r['architecture']==a and r['status']=='COMPLETED'} for a in ARCH])
    cases = [dict(case_id=r['case_id'], architecture=r['architecture'], **profiles(r,gold[r['case_id']])) for r in rows if r['case_id'] in paired]
    metrics = []
    for a in ARCH:
        selected = [r for r in cases if r['architecture']==a]
        c = {k:sum(r[k] for r in selected) for k in ('tp','fp','fn','profiles','exact','upstream_misses','recovered','newly_missed')}
        t,f,n = c['tp'],c['fp'],c['fn']
        metrics.append(dict(architecture=a, final_profile_accuracy=ratio(c['exact'],c['profiles']), final_precision=ratio(t,t+f), final_recall=ratio(t,t+n), final_f1=ratio(2*t,2*t+f+n), final_miss_rate=ratio(n,t+n), observed_verifier_recovery_rate=ratio(c['recovered'],c['upstream_misses']) if a=='MULTI_AGENT' else None, counts=c))
    output = dict(metadata=dict(model=manifest['model'], paired_cases=sorted(paired), reference_status=manifest['reference_status'], scope='Supplementary post-hoc final label expected confirmed allergen profiles on reference-known products; not reconciled upstream output or independent validation. Recovery is observed on these cases only.'), metrics=metrics,cases=cases)
    path=directory/'benchmark_verifier_summary.json'
    path.write_text(json.dumps(output,indent=2,allow_nan=False),encoding='utf-8')
    print(path); print(json.dumps(metrics,indent=2))

if __name__=='__main__': main()
