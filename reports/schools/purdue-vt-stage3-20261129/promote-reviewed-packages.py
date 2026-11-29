"""Promote the two independently reviewed native packages, retaining prior bytes.

Run only after reviewed decisions have landed. All destination paths come from
the ordinary canonical atlas_paths environment; catalogs and assets are untouched.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sqlite3
import zlib

import atlas_paths as P
import overlay_root as O


NATIVE = ('census-faculty.json', 'listings.json', 'census-report.md', 'collection.json.gz',
          'home-departments-school.json', 'pis.json', 'students.json',
          'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json', 'copies.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    assert P.overlay_main() is None, 'use the canonical environment'
    base = P.SCRATCH / 'purdue-vt-stage3-20261129'
    out = base / 'promotion'
    out.mkdir(parents=True, exist_ok=True)
    canonical = json.loads((base / 'canonical-data-paths.json').read_text())
    planned = {}
    if args.apply:
        frozen = json.loads((out / 'plan.json').read_text())
        assert frozen['applied'] is False
        for row in frozen['rows']:
            planned[(row['school'], row['name'])] = (row['source'], row['destination'])
            assert sha(Path(row['source'])) == row['source_sha256'], ('candidate changed after plan', row['source'])
            if row.get('kind') != 'evidence_merge':
                dst = Path(row['destination'])
                assert (sha(dst) if dst.exists() else None) == row['before_sha256'], ('canonical changed after plan', str(dst))

    def bind(school, name, src, dst):
        assert str(dst) == canonical[school][name], ('inherited destination override', school, name, str(dst))
        if args.apply:
            assert (str(src), str(dst)) == planned[(school, name)], ('runtime paths differ from frozen plan', school, name)
    rows = []
    merge = runpy.run_path(str(Path(__file__).with_name('import-source-captures.py')))['merge']
    for school in ('purdue', 'vt'):
        overlay = base / f'{school}-overlay'
        initial = json.loads((overlay / O.RECEIPT).read_text())
        current = O.main_hashes(P.CODE, school, layout=P.data_layout(), tree=P.SCHOOLS_TREE)
        # Only copies changed intentionally through our canonical fixed-inventory
        # recount. Every other original native product must still be unchanged.
        drift = {k: (v, current.get(k)) for k, v in initial.items()
                 if current.get(k) != v and not k.endswith('/copies.json')}
        assert not drift, drift
        sources = json.loads((base / f'{school}-candidate-data-paths.json').read_text())
        for name in NATIVE:
            src, dst = Path(sources[name]), P.data(name, school)
            bind(school, name, src, dst)
            assert src.is_file() and str(src.resolve()).startswith(str(overlay) + '/')
            row = dict(school=school, name=name, source=str(src), destination=str(dst),
                       source_sha256=sha(src), before_sha256=sha(dst) if dst.exists() else None)
            if args.apply:
                backup = out / school / name
                backup.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    assert not backup.exists(), backup
                    shutil.copy2(dst, backup)
                    row['backup'] = str(backup)
                dst.parent.mkdir(parents=True, exist_ok=True)
                tmp = dst.with_name(dst.name + '.purdue-vt-promote')
                # The promotion has its own filesystem publication time. Keep
                # original scientific builtAt/code provenance and exact bytes;
                # copying an older mtime across a later git landing would make
                # the gate falsely call this source-identical package stale.
                shutil.copyfile(src, tmp)
                tmp.replace(dst)
                assert sha(dst) == row['source_sha256']
            rows.append(row)
        # Append exact captures; existing rows and historical errors survive.
        name = 'labpage-audit-captures.sqlite'
        src, dst = Path(sources[name]), P.data(name, school)
        bind(school, name, src, dst)
        rows.append(dict(school=school, name=name, kind='evidence_merge', source=str(src), source_sha256=sha(src), destination=str(dst)))
        if args.apply:
            backup = out / school / name
            with sqlite3.connect(dst) as old, sqlite3.connect(backup) as saved:
                old.backup(saved)
            added = merge(src, dst)
            rows[-1].update(added=added, backup=str(backup))
        if school == 'purdue':
            name = 'cs-related-captures.sqlite'
            src, dst = Path(sources[name]), P.data(name, school)
            bind(school, name, src, dst)
            assert not dst.exists(), 'reconcile an existing Purdue source store first'
            rows.append(dict(school=school, name=name, kind='evidence_merge', source=str(src), source_sha256=sha(src), destination=str(dst)))
            if args.apply:
                # This recovered original archive did not exist canonically.
                with sqlite3.connect(src.resolve().as_uri() + '?mode=ro', uri=True) as old, sqlite3.connect(dst) as saved:
                    old.backup(saved)
        else:
            # Add only the new original+rendered capture, never replace source,
            # robots or live rows in the active canonical school source store.
            name = 'school-captures.sqlite'
            src, dst = Path(sources[name]), P.data(name, school)
            bind(school, name, src, dst)
            rows.append(dict(school=school, name=name, kind='evidence_merge', source=str(src), source_sha256=sha(src), destination=str(dst)))
            if args.apply:
                added = 0
                with sqlite3.connect(src.resolve().as_uri() + '?mode=ro', uri=True) as old, sqlite3.connect(dst) as target:
                    old.row_factory = sqlite3.Row
                    backup = out / school / name
                    with sqlite3.connect(backup) as saved:
                        target.backup(saved)
                    for r in old.execute('select * from js_render'):
                        r = dict(r)
                        if target.execute('select 1 from js_render where url=? and fetched_at=?', (r['url'], r['fetched_at'])).fetchone():
                            continue
                        for field in ('raw', 'dom'):
                            assert hashlib.sha256(zlib.decompress(r[field + '_zlib'])).hexdigest() == r[field + '_sha256']
                        keys = list(r)
                        target.execute('insert into js_render (' + ','.join(keys) + ') values (' + ','.join('?' for _ in keys) + ')', list(r.values()))
                        added += 1
                rows[-1].update(table='js_render', added=added, backup=str(backup))
    receipt = dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(), applied=args.apply,
                   note='Private incremental receipts retained as candidate provenance; not promoted as canonical input identities.', rows=rows)
    path = out / ('applied.json' if args.apply else 'plan.json')
    path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(path)


if __name__ == '__main__':
    main()
