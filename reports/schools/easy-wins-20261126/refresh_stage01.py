"""Apply a verified all-school stage-0/1 checkpoint without recounting native packages.

usage: PYTHONPATH=tools python refresh_stage01.py CHECKPOINT --out-dir REPORT
Copy snapshot.json and onboarding-snapshot.json into REPORT before running render.py.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import school_config as S


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def refresh(checkpoint, folder):
    checks = {r['school']: r for r in checkpoint['schools']}
    assert len(checks) == len(checkpoint['schools']) and set(checks) == set(S.keys())
    for key, check in checks.items():
        for name, expected in check['source_sha256'].items():
            assert digest(P.data(name, key)) == expected, (key, name, 'changed since checkpoint')
        assert digest(S.DIR / f'{key}.toml') == check['charter_sha256'], (key, 'charter changed')
        assert set(check['gates']) == {'0', '1'}
        assert all(g['gate'] in {'pass', 'fail', 'waived'} for g in check['gates'].values())
    documents = {name: json.loads((folder / name).read_text())
                 for name in ['snapshot.json', 'onboarding-snapshot.json']}
    rows = [r for doc in documents.values() for r in doc['rows']]
    assert len(rows) == len(checks) and {r['school'] for r in rows} == set(checks)
    for row in rows:
        check = checks[row['school']]
        native_before = copy.deepcopy(row.get('native'))
        other_gates = {s: g for s, g in row['gates'].items() if s not in {'0', '1'}}
        row['gates'].update({s: dict(g, checked_at_utc=check['at_utc'],
                                      code_commit=checkpoint['code_commit'])
                             for s, g in check['gates'].items()})
        row['roster_coverage'] = copy.deepcopy(check['gates']['1'])
        row['stage01_source_receipt'] = {k: check[k] for k in
                                        ['at_utc', 'source_paths', 'source_sha256', 'charter_sha256']}
        assert native_before == row.get('native')
        assert other_gates == {s: g for s, g in row['gates'].items() if s not in {'0', '1'}}
    first100 = json.loads((Path(__file__).parent / 'first100-cohort.json').read_text())

    def summary(keys):
        selected = [checks[key] for key in keys]
        def incomplete(row):
            return sum(row['gates']['1'][f'roster_years_{kind}'] for kind in ['open', 'partial'])
        return dict(schools=len(selected),
                    stage0_pass=sum(r['gates']['0']['gate'] == 'pass' for r in selected),
                    stage1_pass=sum(r['gates']['1']['gate'] == 'pass' for r in selected),
                    stage0_failing=[r['school'] for r in selected if r['gates']['0']['gate'] != 'pass'],
                    stage1_failing=[r['school'] for r in selected if r['gates']['1']['gate'] != 'pass'],
                    historical_complete=sum(incomplete(r) == 0 for r in selected),
                    incomplete_department_years=sum(incomplete(r) for r in selected))

    original = documents['snapshot.json']
    original['stage01_summary'] = dict(first100=summary(first100), all_configured=summary(checks))
    original['stage01_checkpoint'] = {k: checkpoint[k] for k in ['at_utc', 'code_commit']}
    original['refresh_scope'] = dict(stage01_rechecked_schools=list(checks),
                                     native_measurements_retained=True)
    documents['onboarding-snapshot.json']['all_stage_0_and_1_pass'] = all(
        r['gates'][s]['gate'] == 'pass' for r in rows for s in ['0', '1'])
    for name, doc in documents.items():
        (folder / name).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
    return original['stage01_summary']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint', type=Path)
    parser.add_argument('--out-dir', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(refresh(json.loads(args.checkpoint.read_text()), args.out_dir)), flush=True)
