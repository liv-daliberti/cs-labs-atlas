"""Refresh every configured school, keeping native recounts inside this report.

Run on a compute node with the same interpreter/import environment as refresh.py.
Checkpoint each school; --resume reuses only rows whose recorded inputs agree.
"""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
from zoneinfo import ZoneInfo

import atlas_paths as P
import school_config as S
import stage_gate as G
import refresh_onboarding as R
import paper_code as PC

RECIPE = Path(__file__).resolve().parent


def signature(path):
    return [path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None


def inputs(key):
    paths = {name: P.data(name, key) for name in
             ['rows.json', 'coverage.json', 'hosts.json', 'pis.json', 'students.json',
              'report.json', 'lab_papers.jsonl.gz', 'census-faculty.json']}
    paths['charter'] = S.DIR / f'{key}.toml'
    return paths


def native_measure(key, gates, folder):
    """Use SQLite's consistent backup API for indexed reads off shared storage."""
    catalog = P.store(key) / 'catalog.sqlite'
    if not catalog.is_file():
        return R.measure_native(key, gates, folder)
    original_connect = sqlite3.connect
    with tempfile.TemporaryDirectory(prefix='table-catalog-', dir='/dev/shm') as temporary:
        local = Path(temporary) / 'catalog.sqlite'
        with original_connect(catalog.resolve().as_uri() + '?mode=ro', uri=True, timeout=120) as source:
            with original_connect(local) as target:
                source.backup(target, pages=4096, sleep=0.05)
        digest = hashlib.sha256()
        with local.open('rb') as stream:
            for block in iter(lambda: stream.read(1048576), b''):
                digest.update(block)
        receipt = dict(source=str(catalog), sha256=digest.hexdigest(), bytes=local.stat().st_size,
                       observed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                       method='Consistent read-only SQLite backup; original asset paths retained.')
        def connect(database, *args, **kwargs):
            if str(database) == f'file:{catalog}?mode=ro':
                database = local.as_uri() + '?mode=ro'
            return original_connect(database, *args, **kwargs)
        sqlite3.connect = connect
        try:
            native = R.measure_native(key, gates, folder)
        finally:
            sqlite3.connect = original_connect
        native['catalog_snapshot'] = receipt
        return native


def measure(task):
    key, label, folder, commit = task
    folder = Path(folder)
    # Reuse unchanged-file quality evidence, but keep new cache entries private.
    cache_dir = folder / 'copy-quality' / key
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache = cache_dir / '.copy-quality-cache.jsonl'
    source_cache = P.store(key) / '.copy-quality-cache.jsonl'
    if not cache.exists() and source_cache.is_file():
        shutil.copyfile(source_cache, cache)
    os.environ['COPY_QUALITY_CACHE_DIR'] = str(cache_dir)
    for attempt in range(3):
        print('MEASURE_START', key, 'attempt', attempt + 1, flush=True)
        paths = inputs(key)
        before = {name: signature(path) for name, path in paths.items()}
        stamp = dt.datetime.now(dt.timezone.utc).isoformat()
        ready = all(P.data(name, key).is_file() for name in
                    ['pis.json', 'students.json', 'report.json', 'lab_papers.jsonl.gz', 'census-faculty.json'])
        ready = ready and bool(G.read(P.data('pis.json', key), []))
        gates = {}
        for stage in (range(10) if ready else range(3)):
            print('GATE_START', key, stage, flush=True)
            try:
                gate = G.evaluate(key, stage)
            except Exception as exc:
                gate = dict(stage=stage, gate='error', error=str(exc), items=[str(exc)])
            gates[str(stage)] = dict(gate, checked_at_utc=stamp, code_commit=commit)
        print('NATIVE_RECOUNT_START', key, flush=True)
        try:
            native = native_measure(key, gates, folder)
            code = PC.compute(key)
        except (AssertionError, ValueError):
            if attempt < 2:
                continue
            raise
        changed = [name for name, path in paths.items() if signature(path) != before[name]]
        if changed:
            if attempt < 2:
                continue
            raise RuntimeError(f'{key}: inputs changed during read: {changed}')
        _, coverage = G.g1(key)
        row = dict(school=key, label=label, gates=gates, native=native,
                   paper_code={k: v for k, v in code.items() if k not in ('papers', 'labs')},
                   checked_at_utc=stamp, code_commit=commit, roster_coverage=coverage,
                   input_paths={name: str(path) for name, path in paths.items()},
                   input_signatures=before,
                   source_sha256={name: hashlib.sha256(path.read_bytes()).hexdigest()
                                  for name, path in paths.items() if path.is_file()})
        (folder / 'all-school-results' / f'{key}.json').write_text(json.dumps(row, indent=2) + '\n')
        print(key, native['status'], 'g0=' + gates['0']['gate'], 'g1=' + gates['1']['gate'],
              'open_years=' + str(coverage['roster_years_open'] + coverage['roster_years_partial']), flush=True)
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=RECIPE)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    folder = args.out_dir.resolve()
    (folder / 'all-school-results').mkdir(parents=True, exist_ok=True)
    commit = os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT') or subprocess.check_output(
        ['git', '-C', str(RECIPE), 'rev-parse', 'HEAD'], text=True).strip()
    original = json.loads((RECIPE / 'snapshot.json').read_text())
    onboarding = json.loads((RECIPE / 'onboarding-snapshot.json').read_text())
    old = {row['school']: row for row in original['rows'] + onboarding['rows']}
    keys = S.keys()
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    results, pending = {}, []
    for key in keys:
        path = folder / 'all-school-results' / f'{key}.json'
        prior = json.loads(path.read_text()) if args.resume and path.exists() else None
        if (prior and prior['code_commit'] == commit and
                all(signature(Path(prior['input_paths'][name])) == sig
                    for name, sig in prior['input_signatures'].items())):
            results[key] = prior
        else:
            pending.append((key, old.get(key, {}).get('label') or S.get(key)['name'], str(folder), commit))
    with concurrent.futures.ProcessPoolExecutor(max_workers=int(os.environ.get('ATLAS_REFRESH_WORKERS', '3')), mp_context=multiprocessing.get_context('spawn')) as pool:
        for row in pool.map(measure, pending):
            results[row['school']] = row
    # Check all native packages and source receipts again after the complete run.
    for key in keys:
        row = results[key]
        if any(signature(Path(row['input_paths'][name])) != sig for name, sig in row['input_signatures'].items()):
            results[key] = measure((key, row['label'], str(folder), commit))
    stamp = dt.datetime.now(dt.timezone.utc)
    original_keys = {row['school'] for row in original['rows']}
    original_rows, added_rows = [], []
    for key in keys:
        row = results[key]
        if key in original_keys:
            assert row['native']['status'] == 'measured', (key, 'lost original native package')
            native = dict(row['native'])
            native.pop('status')
            original_rows.append(dict(native, school=key, label=row['label'], gates=row['gates'],
                                      paper_code=row['paper_code'],
                                      roster_coverage=row['roster_coverage'], published=False,
                                      formal_release_included=old[key].get('formal_release_included', False)))
        else:
            prior = old.get(key, {})
            updated = dict(prior, **row)
            updated.pop('stage01_source_receipt', None)
            added_rows.append(updated)
    first100 = json.loads((RECIPE / 'first100-cohort.json').read_text())
    def summary(cohort):
        rr = [results[key] for key in cohort]
        return dict(schools=len(rr), stage0_pass=sum(r['gates']['0']['gate'] == 'pass' for r in rr),
                    stage1_pass=sum(r['gates']['1']['gate'] == 'pass' for r in rr),
                    stage0_failing=[r['school'] for r in rr if r['gates']['0']['gate'] != 'pass'],
                    stage1_failing=[r['school'] for r in rr if r['gates']['1']['gate'] != 'pass'],
                    historical_complete=sum(not (r['roster_coverage']['roster_years_open'] +
                                                  r['roster_coverage']['roster_years_partial']) for r in rr),
                    incomplete_department_years=sum(r['roster_coverage']['roster_years_open'] +
                                                    r['roster_coverage']['roster_years_partial'] for r in rr))
    # A resumed assembly can reuse earlier measurements; retain their actual window.
    started = min(row['checked_at_utc'] for row in results.values())
    original.update(rows=original_rows, started_at_utc=started, generated_at_utc=stamp.isoformat(),
                    generated_at_eastern=stamp.astimezone(ZoneInfo('America/New_York')).isoformat(),
                    main_commit=commit, stage01_summary=dict(first100=summary(first100), all_configured=summary(keys)),
                    refresh_scope=dict(all_configured_schools=keys))
    original.pop('measurement_runs', None)
    original.pop('final_gates_code_commit', None)
    original.pop('partial_native_refresh', None)
    original.pop('stage01_checkpoint', None)
    original['source_signatures_rechecked_at_utc'] = stamp.isoformat()
    onboarding.update(rows=added_rows, generated_at_utc=stamp.isoformat(),
                      generated_at_eastern=original['generated_at_eastern'], code_commit=commit,
                      all_stage_0_and_1_pass=all(r['gates'][str(stage)]['gate'] == 'pass'
                                               for r in added_rows for stage in [0, 1]),
                      scope='Every configured school outside the original 40; native packages measured where available.')
    onboarding.pop('latest_partial_refresh', None)
    (folder / 'snapshot.json').write_text(json.dumps(original, indent=2) + '\n')
    (folder / 'onboarding-snapshot.json').write_text(json.dumps(onboarding, indent=2) + '\n')
    print(json.dumps(original['stage01_summary']), flush=True)


if __name__ == '__main__':
    main()
