"""Read canonical Stage 0–6 gates without recording or transferring reviews.

Run with the pinned checkout's tools on PYTHONPATH. This report is an
observation; it grants no scientific acceptance or publication permission.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

import atlas_paths as P
import evidence_store
import stage_gate


FIRST_TEN = [
    'epfl', 'mit', 'jhu', 'princeton', 'cambridge', 'berkeley',
    'oxford', 'stanford', 'cmu', 'toronto',
]
GUARDED_INPUTS = [
    'pis.json', 'students.json', 'lab_papers.jsonl.gz',
    'student_papers.jsonl.gz', 'report.json', 'labpage-additions.json',
    'labpage-acceptance.json', 'student-recall-check.json',
    'audit-students.json', 'home-departments-school.json',
]


def fingerprint(path):
    path = Path(path)
    if not path.is_file():
        return {'path': str(path), 'missing': True}
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {
        'path': str(path), 'resolved': str(path.resolve()),
        'sha256': digest,
        'bytes': path.stat().st_size,
    }


def observe(school):
    paths = [P.data(name, school) for name in GUARDED_INPUTS]
    store = evidence_store.store_path(school)
    paths.extend([store, Path(str(store) + '-wal')])
    before = {str(p): fingerprint(p) for p in paths}
    gates = {}
    for stage in range(7):
        try:
            gates[str(stage)] = stage_gate.evaluate(school, str(stage))
        except Exception as exc:
            gates[str(stage)] = {
                'gate': 'unknown', 'open': None,
                'error': type(exc).__name__ + ': ' + str(exc),
            }
    after = {str(p): fingerprint(p) for p in paths}
    stable = before == after
    passed = stable and all(
        g.get('gate') == 'pass' and g.get('open') == 0 and not g.get('waiver')
        for g in gates.values()
    )
    return {
        'observed_at': datetime.now(timezone.utc).isoformat(),
        'canonical_only': True, 'stable_guarded_inputs': stable,
        'guarded_inputs': before, 'gates': gates,
        'complete_stage06': passed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--school', action='append', dest='schools')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Refusing to overwrite a dated observation')
    checkout = Path(__file__).resolve().parents[3]
    commit = subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'], cwd=checkout, text=True,
    ).strip()
    schools = list(dict.fromkeys(args.schools or FIRST_TEN))
    results = {}
    for school in schools:
        result = observe(school)
        results[school] = result
        print(json.dumps({
            'school': school, 'complete': result['complete_stage06'],
            'stable': result['stable_guarded_inputs'],
            'open': {n: g.get('items', g.get('error'))
                     for n, g in result['gates'].items()
                     if g.get('gate') != 'pass' or g.get('open')},
        }), flush=True)
    report = {
        'schema': 'ten-school-canonical-stage06-observation/1',
        'observed_at': datetime.now(timezone.utc).isoformat(),
        'research_code_commit': commit,
        'observer_sha256': fingerprint(Path(__file__))['sha256'],
        'schools': schools, 'results': results,
        'completed_schools': [s for s, r in results.items() if r['complete_stage06']],
        'scientific_writes': 0, 'private_candidates_included': False,
        'review_acceptance_transferred': False,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'receipt': str(args.out),
                      'completed': report['completed_schools']}), flush=True)


if __name__ == '__main__':
    main()
