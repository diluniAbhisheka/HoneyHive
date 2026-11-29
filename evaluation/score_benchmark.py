"""Offline scoring against frozen provisional references; no model calls."""
import argparse, json, hashlib
from pathlib import Path
from statistics import mean
ROOT=Path(__file__).resolve().parents[1]
ARCH=('SINGLE_AGENT','MULTI_AGENT')
def ratio(n,d): return n/d if d else None
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def result(report,key): return (report.get(key) or {}).get('result') or {}
def score(row,gold):
    r=row['report']; multi=row['architecture']=='MULTI_AGENT'
    out={'case_id':row['case_id'],'architecture':row['architecture'],'status':row['status'],'duration_seconds':row['duration_seconds']}
    if row['status']!='COMPLETED': return out
    a=result(r,'agent1_output') if multi else r
    b=result(r,'agent2_output') if multi else r
    predicted={p['product_id']:p for p in a.get('affected_products',[])}
    tp=fp=fn=exact=profiles=0
    for p in gold['affected_products']:
        expected=p['confirmed_allergen_ids']
        if expected is None: continue
        actual=set(predicted.get(p['product_id'],{}).get('confirmed_allergen_ids') or [])
        expected=set(expected); tp+=len(actual&expected); fp+=len(actual-expected); fn+=len(expected-actual)
        profiles+=1; exact+=int(p['product_id'] in predicted and actual==expected)
    labels={(p['product_id'],p['label_id']):p for p in r.get('label_verifications',[])}
    label_total=label_correct=missing_total=missing_found=0
    for p in gold['label_verifications']:
        if p['missing_allergen_ids'] is None or p['unsupported_allergen_ids'] is None: continue
        actual=labels.get((p['product_id'],p['label_id']),{})
        m=set(p['missing_allergen_ids']); u=set(p['unsupported_allergen_ids']); am=set(actual.get('missing_allergen_ids') or [])
        label_total+=1; label_correct+=int(bool(actual) and m==am and u==set(actual.get('unsupported_allergen_ids') or []) and p['verification_status']==actual.get('verification_status'))
        missing_total+=len(m); missing_found+=len(m&am)
    def risk(p): return tuple(p.get(k) for k in ('source_product_id','potentially_affected_product_id','allergen_id','production_line_id'))
    expected_risks={risk(p) for p in gold['required_focal_cross_contact_risks']}; actual_risks={risk(p) for p in b.get('cross_contact_risks',[])}
    refs=valid=coverage=passed=0
    for v in r.get('validation_reports',{}).values():
        v=v or {}; x=v.get('reference_validation') or {}; y=v.get('coverage_validation') or {}
        refs+=x.get('total_references',0); valid+=x.get('valid_references',0); coverage+=y.get('total_checks',0); passed+=y.get('passed_checks',0)
    out.update(tp=tp,fp=fp,fn=fn,exact_profiles=exact,profiles=profiles,label_correct=label_correct,label_total=label_total,missing_found=missing_found,missing_total=missing_total,risk_found=len(expected_risks&actual_risks),risk_total=len(expected_risks),valid_references=valid,total_references=refs,coverage_passed=passed,coverage_total=coverage,recheck_count=r.get('recheck_count',0),release_blocked=r.get('production_release_authorized') is False)
    return out

def summarize(rows,architecture,paired):
    all_rows=[r for r in rows if r['architecture']==architecture]; completed=[r for r in all_rows if r['status']=='COMPLETED']; selected=[r for r in completed if r['case_id'] in paired]
    def s(k): return sum(r[k] for r in selected)
    tp,fp,fn=s('tp'),s('fp'),s('fn')
    return dict(system='Single-Agent AI' if architecture==ARCH[0] else 'Multi-Agent AI',attempted=len(all_rows),completed=len(completed),failed=len(all_rows)-len(completed),paired_cases=len(selected),allergen_accuracy=ratio(s('exact_profiles'),s('profiles')),precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1_score=ratio(2*tp,2*tp+fp+fn),critical_miss_rate=ratio(fn,tp+fn),label_discrepancy_detection=ratio(s('missing_found'),s('missing_total')),label_exact_match=ratio(s('label_correct'),s('label_total')),cross_contact_detection=ratio(s('risk_found'),s('risk_total')),evidence_reference_validity=ratio(s('valid_references'),s('total_references')),evidence_coverage=ratio(s('coverage_passed'),s('coverage_total')),false_alerts=None,verifier_error_detection=None,api_calls=None,estimated_cost_usd=None,avg_execution_seconds=mean(r['duration_seconds'] for r in selected) if selected else None,rechecks=s('recheck_count'),counts={k:s(k) for k in ('tp','fp','fn','profiles','exact_profiles','label_total','label_correct','missing_total','missing_found','risk_total','risk_found','total_references','valid_references','coverage_total','coverage_passed')})

def main():
    p=argparse.ArgumentParser(); p.add_argument('--run-name',default='heldout_v1'); args=p.parse_args()
    directory=ROOT/'evaluation_results'/'benchmark_runs'/args.run_name
    raw=read(directory/'raw_results.json'); manifest=raw['metadata']; split=manifest['split']
    gold_path=ROOT/'data'/'gold'/('held_out_gold_answers_draft.json' if split=='held_out' else 'detailed_gold_answers_draft.json')
    relative=gold_path.relative_to(ROOT).as_posix()
    if hashlib.sha256(gold_path.read_bytes()).hexdigest()!=manifest['fingerprints'].get(relative): raise SystemExit('Reference file differs from benchmark manifest')
    gold={g['case_id']:g for g in read(gold_path)}
    expected={(c,a) for c in manifest['case_ids'] for a in ARCH}; actual=[(r['case_id'],r['architecture']) for r in raw['results']]
    if len(actual)!=len(expected) or set(actual)!=expected: raise SystemExit('Incomplete or duplicate execution records')
    rows=[score(r,gold[r['case_id']]) for r in raw['results']]
    paired=set.intersection(*[{r['case_id'] for r in rows if r['architecture']==a and r['status']=='COMPLETED'} for a in ARCH])
    summary={'metadata':{'dataset_name':split,'dataset_size':len(manifest['case_ids']),'model':manifest['model'],'paired_completed_cases':sorted(paired),'reference_status':manifest['reference_status'],'metric_scope':'Confirmed allergen group IDs on reference-known affected products; paired completed cases only. Missing-label recall and focal cross-contact recall; not exhaustive. Critical miss rate is confirmed-allergen miss rate, not clinical severity. Precautionary statements and specific identities not scored. No independent human baseline. Null means unavailable or undefined. Evidence checks are not semantic proof.'},'metrics':[summarize(rows,a,paired) for a in ARCH],'cases':rows}
    path=directory/'benchmark_summary.json'; path.write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8'); print(path); print(json.dumps(summary['metrics'],indent=2))
if __name__=='__main__': main()
