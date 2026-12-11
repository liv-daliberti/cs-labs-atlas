"""Replay a sealed, individually reviewed Michigan plan through evidence-store APIs.

Preimages are checked in full before any write. A canonical application also
requires a source-independent final native review receipt. This never imports
or replaces an existing store and never edits managed JSON directly.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import runpy

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import evidence_store as E


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scientific_preimage(stores):
    """Header-independent logical source history, excluding separate audit runs."""
    with closing(E.connect(E.store_path('michigan', stores))) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        state = {}
        for name, order in [('meta', 'key'), ('layer', 'scope,name'), ('evidence', 'id'),
                            ('write_log', 'id'), ('meta_log', 'id')]:
            if name in tables:
                columns = [r[1] for r in db.execute('PRAGMA table_info(' + name + ')')]
                state[name] = dict(columns=columns, rows=db.execute('SELECT * FROM ' + name + ' ORDER BY ' + order).fetchall())
    return hashlib.sha256(json.dumps(state, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def apply(plan_path, expected_sha, stores, view, receipt_path, canonical=False):
    assert sha(plan_path) == expected_sha, 'Plan checksum changed'
    plan = json.loads(Path(plan_path).read_text())
    sealer = runpy.run_path(str(Path(__file__).with_name('seal_private_plan.py')))
    sealer['check_approved'](plan)
    assert plan['school'] == 'michigan' and plan['all84_source_cases_researched']
    assert plan['independent_source_review']['verdict'] == 'pass'
    operation_sha = hashlib.sha256(json.dumps(
        dict(new_layers=plan['new_layers'], operations=plan['operations']),
        ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    assert operation_sha == plan['scientific_operations_sha256']
    for ref in plan['receipts']:
        assert sha(ref['path']) == ref['sha256'], ref
    target = E.store_path('michigan', stores).resolve()
    assert target.is_file(), 'Prepare a SQLite backup of the baseline first; never import'
    assert canonical == (target == E.store_path('michigan').resolve())
    if canonical:
        ref = plan['final_native_review']
        assert sha(ref['path']) == ref['sha256']
        review = json.loads(Path(ref['path']).read_text())
        assert review['verdict'] == 'pass' and review['canonical_promotion_approved'] is True
        assert review['reviewer'] not in plan['source_workers'] + [plan['decided_by']]
        assert review['scientific_operations_sha256'] == operation_sha
    assert scientific_preimage(stores) == plan['scientific_preimage_sha256']
    assert not Path(receipt_path).exists(), 'Retain application receipts'
    if E.shared_of('michigan') == 'store':
        shared = E.shared_texts('michigan', view, stores)
        assert all(cur is not None and cur == new for cur, new in shared.values()), (
            'Seed the private shared reviewed files from the canonical baseline before any store writes')
    existing_layers = E.rendered('michigan', stores)
    new_layers = plan['new_layers']
    assert len({x['name'] for x in new_layers}) == len(new_layers)
    assert not set(existing_layers).intersection(x['name'] for x in new_layers)
    seen = set()
    for op in plan['operations']:
        location = (op['layer'], op.get('entry_key'), op.get('sub_key'), op.get('before_id'))
        assert location not in seen, 'Duplicate operation'
        seen.add(location)
        if op.get('before_id') is not None:
            rows = [r for r in E.find('michigan', op['layer'], stores_dir=stores) if r[0] == op['before_id']]
            assert len(rows) == 1 and rows[0][5] == op['before_record'], location
        elif op['layer'] in existing_layers:
            assert not E.find('michigan', op['layer'], key=op['entry_key'], stores_dir=stores), location
    for layer in new_layers:
        E.add_layer('michigan', layer['name'], shape=layer['shape'], stores_dir=stores, root=view)
    applied = []
    for op in plan['operations']:
        ident = E.record('michigan', op['layer'], op['record'], source=op['source'],
                         decided_by=plan['decided_by'], reviewed_by=plan['independent_source_review']['reviewer'],
                         supersede=op.get('before_id'), entry_key=op.get('entry_key'),
                         sub_key=op.get('sub_key'), container=op.get('container'), shared=op.get('shared', False),
                         stores_dir=stores, note=op['note'])
        applied.append(dict(layer=op['layer'], entry_key=op.get('entry_key'),
                            superseded_id=op.get('before_id'), evidence_id=ident))
    E.sync('michigan', view, stores)
    assert not E.check_view('michigan', root=view, stores_dir=stores)
    result = dict(school='michigan', plan=dict(path=str(Path(plan_path).resolve()), sha256=expected_sha),
                  canonical_scientific_writes=canonical, target=str(target), operations=applied,
                  source_history_after_sha256=scientific_preimage(stores),
                  reviewed_sha256={n: hashlib.sha256(t.encode()).hexdigest() for n, t in E.rendered('michigan', stores).items()})
    with Path(receipt_path).open('x') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--plan-sha256', required=True)
    parser.add_argument('--stores', type=Path, required=True)
    parser.add_argument('--view', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--canonical', action='store_true')
    args = parser.parse_args()
    result = apply(args.plan, args.plan_sha256, args.stores, args.view, args.receipt, args.canonical)
    print('STORE_PLAN_APPLIED', len(result['operations']), result['canonical_scientific_writes'])
