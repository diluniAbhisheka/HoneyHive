"""Run a fixed-model paired benchmark; no gold answers enter the agents."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter
from datetime import datetime, timezone
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
ARCHITECTURES = ('SINGLE_AGENT', 'MULTI_AGENT')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def fingerprint():
    files = []
    for folder in ('agents', 'baseline', 'workflow', 'tools', 'data'):
        for p in (ROOT / folder).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:
                files.append(p)
    files += [ROOT / 'requirements.txt', Path(__file__)]
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in sorted(files)}

def save(path, obj):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    temp.replace(path)

def execute(case, architecture, runners):
    start = perf_counter()
    try:
        report = runners[architecture](deepcopy(case))
        if not isinstance(report, dict) or report.get('workflow_status') not in ('COMPLETED', 'FAILED'):
            raise ValueError('Unexpected report format')
        status = report['workflow_status']
    except Exception as exc:
        status = 'FAILED'
        report = {'workflow_status': status, 'error_type': type(exc).__name__, 'production_release_authorized': False}
    return {'case_id': case['case_id'], 'architecture': architecture, 'status': status,
            'duration_seconds': round(perf_counter()-start, 3), 'report': report,
            'finished_at': datetime.now(timezone.utc).isoformat()}

def run(cases, directory, manifest, runners):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / 'manifest.json'
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8')) != manifest:
            raise SystemExit('Inputs/model/code changed. Use a new run name; existing results preserved.')
    else:
        save(path, manifest)
    for case in cases:
        for architecture in ARCHITECTURES:
            path = directory / f"{case['case_id']}_{architecture}.json"
            if path.exists():
                print('SKIP saved:', path.stem, flush=True)
                continue
            print('RUN:', path.stem, flush=True)
            result = execute(case, architecture, runners)
            save(path, result)
            print(result['status'], result['duration_seconds'], 'seconds', flush=True)
    results = [json.loads((directory / f"{c['case_id']}_{a}.json").read_text(encoding='utf-8')) for c in cases for a in ARCHITECTURES]
    save(directory / 'raw_results.json', {'metadata': manifest, 'results': results})
    print('Completed:', sum(r['status']=='COMPLETED' for r in results), '/', len(results), flush=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['held_out','development'], default='held_out')
    parser.add_argument('--model', default='gemini-2.5-flash')
    parser.add_argument('--run-name', default='heldout_v1')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if not args.run_name.isascii() or not args.run_name.replace('_','').replace('-','').isalnum():
        parser.error('Use letters, numbers, underscores or hyphens for run name')
    cases = json.loads((ROOT/'data'/'cases'/f'{args.split}_cases.json').read_text(encoding='utf-8'))
    ids = [c['case_id'] for c in cases]
    if len(ids) != (8 if args.split=='held_out' else 24) or len(set(ids)) != len(ids):
        raise SystemExit('Unexpected case count or duplicate IDs')
    if args.dry_run:
        print('Model:', args.model, '\nCases:', ', '.join(ids), '\nPlanned executions:', len(ids)*2, '\nNo API calls made.')
        return
    from dotenv import load_dotenv
    load_dotenv(ROOT/'.env')
    os.environ['GEMINI_MODEL'] = args.model
    if not (os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')):
        raise SystemExit('Missing Gemini API key')
    from baseline.pipeline import run_baseline_pipeline
    from workflow.graph import workflow
    manifest = {'split': args.split, 'model': args.model, 'case_ids': ids,
                'reference_status': 'PROVISIONAL_NOT_INDEPENDENTLY_VALIDATED', 'fingerprints': fingerprint()}
    run(cases, ROOT/'evaluation_results'/'benchmark_runs'/args.run_name, manifest,
        {'SINGLE_AGENT': run_baseline_pipeline, 'MULTI_AGENT': lambda case: workflow.invoke({'case':case})['final_report']})

if __name__ == '__main__':
    main()
