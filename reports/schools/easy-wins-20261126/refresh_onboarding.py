"""Refresh the tracked onboarding cohort's gates without rebuilding scientific packages.

Use the project's configured PYTHONPATH and school-config root, as for refresh.py.
The initial cohort and display labels come from onboarding-snapshot.json. --native
recounts available native packages and isolates its copy counts in the report output
directory. Run render.py afterwards to update the table and CSV.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

import atlas_paths as P
import school_config as S
import stage_gate as G


def measure_native(key, gates, out_dir, *, recount_copies=True):
    """Recount the native package with the same student, paper, home and copy definitions as refresh.py."""
    import gzip
    import lab_paper_copies as C
    import pi_states as PS
    from pihier.links import student_role_ok

    names = ['pis.json', 'students.json', 'report.json', 'lab_papers.jsonl.gz',
             'census-faculty.json', 'home-departments-school.json', 'lab-websites.json']
    paths = {name: P.data(name, key) for name in names}
    missing = [name for name in names[:5] if not paths[name].is_file()]
    if missing:
        return dict(status='unmeasured', reason='Native package missing: ' + ', '.join(missing))

    def signature(path):
        return [path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None

    before = {name: signature(path) for name, path in paths.items()}
    pis = G.read(paths['pis.json'], [])
    assert isinstance(pis, list) and len({pi['pi'] for pi in pis}) == len(pis), (key, 'PI census')
    if not pis:
        return dict(status='unmeasured', reason='Native package contains no admitted PIs; no coverage denominator')
    students = G.read(paths['students.json'], {})
    report = G.read(paths['report.json'], {})
    ns = sum(any(student_role_ok(student) for student in students.get(pi['pi'], [])) for pi in pis)
    np = sum(pi.get('counts', {}).get('labPapers', 0) > 0 for pi in pis)
    assert np == report['counts']['pis_with_lab_papers'], (key, 'paper recount mismatch')
    with gzip.open(paths['lab_papers.jsonl.gz'], 'rt') as stream:
        papers = [json.loads(line) for line in stream if line.strip()]
    unique = len({paper['work'] or paper['oa'] for paper in papers})
    copies_dir = out_dir / 'onboarding-copy-counts' / key
    if recount_copies:
        copies_dir.mkdir(parents=True, exist_ok=True)
    original_write, original_attach = P.data_w, C.attach_ledger

    def private_write(name, school=None, **kwargs):
        assert name == 'copies.json' and school == key
        return copies_dir / name

    try:
        P.data_w = private_write
        C.attach_ledger = lambda school, out=None: original_attach(school, out=copies_dir)
        if recount_copies:
            C.run(key)
    finally:
        P.data_w, C.attach_ledger = original_write, original_attach
    copies = G.read(copies_dir / 'copies.json', {})['summary'] if recount_copies else None
    if recount_copies:
        assert copies['lab_papers'] == unique, (key, 'copy denominator differs from current inventory')
    done = total = None
    if gates['3']['gate'] != 'error':
        inventory = PS.Names(key)
        excluded = set(PS._build_excluded(key))
        opened = {inventory.of(item) for item in gates['3'].get('unwaived_items', gates['3'].get('items', []))}
        opened.discard(None)
        opened -= excluded
        total = len(inventory.pis)
        done = total - len(opened)
        assert 0 <= done <= total
    changed = [name for name, path in paths.items() if signature(path) != before[name]]
    assert not changed, (key, 'native inputs changed during measurement', changed)
    return dict(status='measured', pis=len(pis), pis_with_students=ns, pis_with_papers=np,
                student_percent=100 * ns / len(pis), paper_percent=100 * np / len(pis),
                inputs_changed_during_read=changed,
                pis_student_count_agrees=ns == sum(pi.get('counts', {}).get('students', 0) > 0 for pi in pis),
                stored_pis_with_students=sum(pi.get('counts', {}).get('students', 0) > 0 for pi in pis),
                report_pis_with_members=report.get('counts', {}).get('pis_with_students'),
                student_rows=sum(sum(student_role_ok(student) for student in students.get(pi['pi'], [])) for pi in pis),
                member_rows=sum(len(members) for members in students.values()),
                stage3_done=done, stage3_total=total, copies=copies, unique_papers=unique,
                pi_paper_rows=len(papers), built_at=report.get('builtAt'),
                measured_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                sources={name: str(path) for name, path in paths.items()}, source_signatures=before,
                source_sha256={name: hashlib.sha256(path.read_bytes()).hexdigest()
                               for name, path in paths.items() if path.is_file()},
                copy_recount_path=str(copies_dir / 'copies.json') if recount_copies else None,
                native_build_receipt_present=paths['report.json'].with_name('.incremental-build.json').is_file(),
                native_provenance=report.get('provenance'))


def main():
    recipe = Path(__file__).parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=recipe / 'onboarding-snapshot.json')
    ap.add_argument('--out-dir', type=Path, default=Path(os.environ.get('ATLAS_PROGRESS_OUT_DIR', recipe)))
    ap.add_argument('--native', action='store_true', help='Recount available native packages and evaluate all ten gates')
    ap.add_argument('--stages', type=int, nargs='+', default=[0, 1], choices=range(10))
    args = ap.parse_args()
    doc = json.loads(args.source.read_text())
    repo = recipe.parents[2]
    commit = os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT') or subprocess.check_output(
        ['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    stamp = dt.datetime.now(dt.timezone.utc)
    stages = list(range(10)) if args.native else sorted({0, 1, *args.stages})
    keys = [row['school'] for row in doc['rows']]
    assert len(keys) == len(set(keys)), 'duplicate tracked school'
    for row in doc['rows']:
        key = row['school']
        gates = row.setdefault('gates', {})
        native_ready = all(P.data(name, key).is_file() for name in
                           ['pis.json', 'students.json', 'report.json', 'lab_papers.jsonl.gz', 'census-faculty.json'])
        native_ready = native_ready and bool(G.read(P.data('pis.json', key), []))
        evaluated_stages = stages if not args.native or native_ready else [stage for stage in stages if stage <= 2]
        for stage in evaluated_stages:
            try:
                gate = G.evaluate(key, stage)
            except Exception as exc:
                gate = dict(stage=stage, gate='error', error=str(exc), items=[str(exc)])
            gates[str(stage)] = dict(gate, checked_at_utc=stamp.isoformat(), code_commit=commit)
        row.update(checked_at_utc=stamp.isoformat(), code_commit=commit)
        if args.native:
            row['native'] = measure_native(key, gates, args.out_dir)
        paths = [(str((S.DIR / f'{key}.toml').relative_to(repo)), S.DIR / f'{key}.toml')]
        paths += [(P.rel_label(P.data(name, key)), P.data(name, key)) for name in ['rows.json', 'coverage.json']]
        paths += [(name, repo / name) for name in row.get('reviewed_manifests', [])]
        row['source_sha256'] = {label: hashlib.sha256(path.read_bytes()).hexdigest()
                                for label, path in paths if path.is_file()}
        print(key, ', '.join(f'{stage}: {gates[str(stage)]["gate"]}' for stage in evaluated_stages), flush=True)
    doc.update(generated_at_utc=stamp.isoformat(),
               generated_at_eastern=stamp.astimezone(ZoneInfo('America/New_York')).isoformat(),
               code_commit=commit,
               all_stage_0_and_1_pass=all(row['gates'][str(stage)]['gate'] == 'pass'
                                        for row in doc['rows'] for stage in [0, 1]))
    if args.native:
        doc['scope'] = ('All 21 requested schools tracked; available native packages recounted with the original '
                        '40-school metrics and all ten gates evaluated where a nonempty native package exists. '
                        'Scores remain provisional until census and native build inputs are settled.')
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / 'onboarding-snapshot.json').write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
