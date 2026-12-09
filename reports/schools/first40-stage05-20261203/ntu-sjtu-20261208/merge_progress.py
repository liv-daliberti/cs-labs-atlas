"""Merge only verified NTU/SJTU measurements; reconcile the older cohort report.

No school data writes. The default writes a reviewable report bundle to a new
output directory; --apply installs that bundle into this report checkout.
"""
import argparse
import collections
import copy
import csv
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess

if not __debug__:
    raise RuntimeError('Progress integration requires assertions enabled.')

ROOT = Path(__file__).resolve().parents[4]
TARGETS = ('ntu', 'sjtu')
RECONCILED = ('whu', 'seu') + TARGETS
PROGRESS_FILES = ('snapshot.json', 'snapshot-ranked.json', 'table.md', 'table.csv', 'table.txt', 'validation.json')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def strict_gates(row):
    for stage in map(str, range(6)):
        gate = row['gates'][stage]
        assert gate['gate'] == 'pass' and gate['open'] == 0, (row['school'], stage, gate)
        for field in ('items', 'unwaived_items', 'waived_items'):
            assert gate[field] == [], (row['school'], stage, field)
        assert gate['waiver'] is None, (row['school'], stage, 'waiver')


def successful_job(job):
    assert re.fullmatch(r'\d+(?:_\d+)?', job), 'Use an actual terminal Slurm job ID.'
    result = subprocess.check_output(['sacct', '-n', '-P', '-j', job,
                                     '--format=JobIDRaw,State,ExitCode'], text=True)
    matches = [line.split('|')[1:3] for line in result.splitlines()
               if line.split('|')[0] == job]
    assert matches == [['COMPLETED', '0:0']], (job, matches)
    return {'job': job, 'state': 'COMPLETED', 'exit_code': '0:0'}


def source_ref(path):
    return {'path': str(Path(path).resolve()), 'sha256': digest(path)}


def reviewed_conservation(key, record):
    """Accept only the independently signed finite SJTU transition protocol."""
    assert key == 'sjtu' and record['all_admitted_facts_preserved'] is False
    assert record['literal_native_facts_preserved'] is False
    assert record['all_valid_admitted_facts_preserved'] and record['prior_observations_archived']
    assert record['unexplained_missing'] == {}
    module_path = ROOT / 'reports/schools/sjtu-stage5-finish-20261208/reconcile_native.py'
    delta = subprocess.check_output(['git', '-C', str(ROOT), 'diff', '--name-only',
                                    record['producer_commit'], '--', str(module_path.relative_to(ROOT))], text=True)
    assert not delta.strip(), 'Finite conservation checker differs from the producer.'
    spec = importlib.util.spec_from_file_location('reconcile_native', module_path)
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    candidate = Path(record['candidate'])
    result = checker.reconcile(candidate)
    assert result == record['reviewed_conservation'] == load(candidate / 'reconciliation.json')
    assert result['literal_missing'] == record['missing'] and result['unexplained_missing'] == {}
    applied = load(record['applied_receipt']['path'])
    assert digest(record['applied_receipt']['path']) == record['applied_receipt']['sha256']
    assert digest(candidate / 'reconciliation.json') == applied['checks']['receipt_sha256']['reconciliation.json']


def delivery_proof(path, key, P):
    """Accept an applied output receipt, or explicit independent canonical check.

    Independent format: {school, canonical:true, gates, files:[{name,path,sha256}]}.
    A multi-school verification may instead contain a schools mapping.
    """
    document = load(path)
    record = document.get('schools', {}).get(key, document)
    if record.get('applied') is True:
        if record.get('checks', {}).get('school'):
            assert record['checks']['school'] == key
        if 'canonical_gates' in record:
            strict_gates(dict(school=key, gates=record['canonical_gates']))
        if 'school' in record:
            assert record['school'] == key
        applied = record.get('exact_apply_receipt', record)
        assert applied['applied'] is True
        checks = applied.get('checks', {})
        if checks.get('literal_native_facts_preserved') is False:
            candidate = Path(checks['candidate'])
            reviewed_conservation(key, dict(
                all_admitted_facts_preserved=False, literal_native_facts_preserved=False,
                all_valid_admitted_facts_preserved=checks['all_valid_admitted_facts_preserved'],
                prior_observations_archived=checks['prior_observations_archived'],
                unexplained_missing=checks['unexplained_missing'], missing=checks['literal_missing'],
                producer_commit=checks['producer_commit'], candidate=str(candidate),
                reviewed_conservation=load(candidate / 'reconciliation.json'),
                applied_receipt=source_ref(path)))
        if 'outputs' in applied:
            assert record['status'] == 'complete' and record['canonical_verified'] is True
            strict_gates(record)
            assert record['native_job']['state'] == 'COMPLETED' and record['native_job']['exit_code'] == '0:0'
            files = [dict(v, name=name, path=v['destination']) for name, v in applied['outputs'].items()]
        else:
            files = [{'name': r['name'], 'path': r['destination'], 'sha256': r['after']['sha256']}
                     for r in applied['rows']]
    else:
        assert record['school'] == key and record['canonical'] is True
        strict_gates(record)
        if 'canonical_outputs' in record:
            assert record['all_0_to_5_pass'] is True
            if record['all_admitted_facts_preserved'] is True:
                assert record['missing'] == {}
            else:
                reviewed_conservation(key, record)
            assert record['producer_state'] == 'COMPLETED' and record['producer_exit_code'] == '0:0'
            files = [dict(v, name=name) for name, v in record['canonical_outputs'].items()]
        else:
            files = record['files']
    verified = {}
    for file in files:
        expected = (P.school_part(key, 'derived') / 'report.md' if file['name'] == 'report.md'
                    else P.data(file['name'], key))
        actual = Path(file['path'])
        assert actual.resolve() == expected.resolve(), (key, 'noncanonical proof path', file)
        assert digest(actual) == file['sha256'], (key, 'stale delivery proof', file['name'])
        verified[file['name']] = file
    assert {'pis.json', 'students.json', 'lab_papers.jsonl.gz', 'report.json'} <= set(verified)
    audit_sha = record.get('independently_signed_audit_sha256') or record.get('checks', {}).get('signed_identity_audit_sha256')
    if audit_sha:
        assert digest(P.data('audit-identity.json', key)) == audit_sha, (key, 'signed audit changed after canonical verification')
    return dict(source_ref(path), verified_canonical_files=verified, original_verification_record=record)


def cohort_row(row, measurement, metadata):
    gates = {str(i): copy.deepcopy(row['gates'][str(i)]) for i in range(6)}
    strict_gates(dict(school=row['school'], gates=gates))
    return dict(school=row['school'], code_commit=metadata['main_commit'],
                measured_at_utc=row['measured_at_utc'], stable_inputs=True,
                changed_inputs=[], gates=gates, all_0_to_5_pass=True,
                source_measurement=source_ref(measurement),
                source_input_guard={'sources': row['sources'], 'source_signatures': row['source_signatures']},
                open_findings=[], finding_counts={}, openalex_candidates=0, openalex_ambiguous=0)


def csv_status(path, rows):
    fields = ['school', 'through_stage_5'] + [f'stage_{s}' for s in range(6)]
    fields += ['open_findings', 'missing_anchor', 'zero_yield', 'identity_audit',
               'openalex_candidates', 'measured_at_utc']
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(school=row['school'], through_stage_5='PASS' if row['all_0_to_5_pass'] else 'OPEN',
                **{f'stage_{s}': row['gates'][str(s)]['gate'] for s in range(6)},
                open_findings=len(row['open_findings']),
                **{k: row['finding_counts'].get(k, 0) for k in ('missing_anchor', 'zero_yield', 'identity_audit')},
                openalex_candidates=row['openalex_candidates'], measured_at_utc=row['measured_at_utc']))


def main(args):
    runpy.run_path(str(ROOT / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    assert P.overlay_main() is None, 'Canonical progress may not come from a private overlay.'
    recipe = ROOT / 'reports/schools/easy-wins-20261126'
    cohort = ROOT / 'reports/schools/first40-stage05-20261203'
    snapshot = load(recipe / 'snapshot.json')
    old_status = load(cohort / 'status.json')
    old_rows = {r['school']: r for r in snapshot['rows']}
    assert len(old_rows) == 40 and len(old_status['rows']) == 40
    assert old_status['through_stage_5'] == 32, 'Expected historical 32 checkpoint; inspect another baseline explicitly.'
    assert sum(all(r['gates'][str(i)]['gate'] == 'pass' for i in range(6)) for r in old_rows.values()) == 34
    assert not args.output.exists(), 'Use a fresh output directory to preserve prior attempts.'
    task_report = cohort / 'ntu-sjtu-20261208'
    if args.apply:
        assert not (task_report / 'history').exists() and not (task_report / 'final-progress-receipt.json').exists(), 'Final report already installed; preserve it and inspect before another merge.'
    proofs = {}
    for spec in args.verification:
        key, path = spec.split('=', 1)
        assert key in TARGETS and key not in proofs
        proofs[key] = delivery_proof(Path(path), key, P)
    assert set(proofs) == set(TARGETS), 'Provide canonical delivery or verification receipts for both schools.'
    terminal = successful_job(args.job)
    assert args.measurement_root.name == 'progress-' + args.job, 'Measurement directory must belong to the verified terminal job.'
    measurements = {key: args.measurement_root / key / 'snapshot.json' for key in TARGETS}
    measured = {key: load(path) for key, path in measurements.items()}
    rows = {}
    for key in TARGETS:
        document = measured[key]
        assert [r['school'] for r in document['rows']] == [key]
        row = copy.deepcopy(document['rows'][0])
        assert row['inputs_changed_during_read'] == []
        strict_gates(row)
        for name, signature in row['source_signatures'].items():
            path = Path(row['sources'][name])
            current = [path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None
            assert signature == current, (key, 'stale measurement', name)
            if name in proofs[key]['verified_canonical_files']:
                assert path.resolve() == P.data(name, key).resolve()
        assert all(name in row['sources'] for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'report.json'))
        rows[key] = row
    # Accepted WHU/SEU results are retained historical observations, not a fresh recount.
    for key in ('whu', 'seu'):
        receipt_path = ROOT / f'reports/schools/{key}-stage5-close-20261208/checks/progress-refresh.json'
        receipt = load(receipt_path)
        assert receipt['school'] == key and receipt['state'] == 'COMPLETED' and receipt['exit_code'] == '0:0'
        measurement = Path(receipt['measurement_source'])
        assert digest(measurement) == receipt['measurement_sha256']
        document = load(measurement)
        assert [r['school'] for r in document['rows']] == [key]
        original = document['rows'][0]
        assert {k: v for k, v in original.items() if k != 'published'} == {k: v for k, v in old_rows[key].items() if k != 'published'}
        strict_gates(original)
        measurements[key] = measurement
        measured[key] = document
        rows[key] = old_rows[key]
        proofs[key] = dict(source_ref(receipt_path), historical_measurement=source_ref(measurement))
    website = load(recipe / 'website-publication.json')
    originals = [recipe / name for name in PROGRESS_FILES] + [recipe / 'onboarding-snapshot.json',
        recipe / 'website-publication.json', cohort / 'status.json', cohort / 'status.csv', cohort / 'README.md']
    original_hashes = {str(p): digest(p) for p in originals}
    args.output.mkdir(parents=True)
    history = args.output / 'history'
    for path in originals:
        target = history / path.relative_to(ROOT / 'reports/schools')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    progress = args.output / 'easy-wins-20261126'
    progress.mkdir()
    for key in TARGETS:
        rows[key]['published'] = key in website['schools']
    snapshot['rows'] = [rows[r['school']] if r['school'] in TARGETS else r for r in snapshot['rows']]
    snapshot['generated_at_eastern'] = max(measured[k]['generated_at_eastern'] for k in TARGETS)
    snapshot['generated_at_utc'] = max(rows[k]['measured_at_utc'] for k in TARGETS)
    snapshot['main_commit'] = measured[TARGETS[0]]['main_commit']
    assert len({measured[k]['main_commit'] for k in TARGETS}) == 1
    snapshot['refresh_scope'] = dict(remeasured_schools=list(TARGETS), other_school_measurements_retained=True,
        measurement_sources={k: source_ref(measurements[k]) for k in TARGETS},
        prior_snapshot_sha256=original_hashes[str(recipe / 'snapshot.json')], terminal_job=terminal)
    dump(progress / 'snapshot.json', snapshot)
    shutil.copy2(recipe / 'onboarding-snapshot.json', progress / 'onboarding-snapshot.json')
    old_output = os.environ.get('ATLAS_PROGRESS_OUT_DIR')
    os.environ['ATLAS_PROGRESS_OUT_DIR'] = str(progress)
    try:
        runpy.run_path(str(recipe / 'render.py'), run_name='__main__')
    finally:
        if old_output is None:
            os.environ.pop('ATLAS_PROGRESS_OUT_DIR', None)
        else:
            os.environ['ATLAS_PROGRESS_OUT_DIR'] = old_output
    after = load(progress / 'snapshot.json')
    assert {k: v for k, v in old_rows.items() if k not in TARGETS} == {r['school']: r for r in after['rows'] if r['school'] not in TARGETS}
    validation = load(progress / 'validation.json')
    assert validation['tracked_rows'] == 61 and validation['newly_measured_schools'] == list(TARGETS)
    status = copy.deepcopy(old_status)
    replacements = {k: cohort_row(rows[k], measurements[k], measured[k]) for k in RECONCILED}
    status['rows'] = [replacements.get(r['school'], r) for r in status['rows']]
    status.update(generated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        through_stage_5=sum(r['all_0_to_5_pass'] for r in status['rows']),
        all_through_stage_4=all(all(r['gates'][str(i)]['gate'] == 'pass' for i in range(5)) for r in status['rows']),
        outstanding_schools=[r['school'] for r in status['rows'] if not r['all_0_to_5_pass']],
        finding_counts=dict(sum((collections.Counter(r['finding_counts']) for r in status['rows']), collections.Counter())),
        openalex_candidates=sum(r['openalex_candidates'] for r in status['rows']),
        refresh_scope=dict(reconciled_schools=list(RECONCILED), newly_measured_schools=list(TARGETS),
            other_36_status_rows_unchanged=True, historical_observations_retained=True,
            previous_status_sha256=original_hashes[str(cohort / 'status.json')]))
    assert {r['school']: r for r in old_status['rows'] if r['school'] not in RECONCILED} == {r['school']: r for r in status['rows'] if r['school'] not in RECONCILED}
    assert status['through_stage_5'] == 36
    assert set(status['outstanding_schools']) == {'michigan', 'hit', 'kaist', 'uestc'}
    out_cohort = args.output / cohort.name
    dump(out_cohort / 'status.json', status)
    csv_status(out_cohort / 'status.csv', status['rows'])
    counts = '\n'.join(f"| {r['school'].upper()} | {len(r['open_findings']):,} | {r['measured_at_utc']} |"
                       for r in status['rows'] if not r['all_0_to_5_pass'])
    intro = ('# Original forty schools through stage five\n\n'
        '**Final NTU/SJTU canonical checkpoint: 36/40 pass every gate 0–5. All 40 pass gates 0–4.**\n\n'
        'NTU and SJTU were recounted after canonical delivery and strict empty-finding, empty-waiver gate checks. '
        'WHU and SEU retain their previously accepted dated measurements; the older cohort report is reconciled from 32 to 36. '
        'The other 38 raw progress rows and other 36 cohort status rows are unchanged. '
        'Source hashes, exact counts and terminal measurement job are in [the integration receipt](ntu-sjtu-20261208/final-progress-receipt.json).\n\n'
        '| Remaining school | Recorded findings | Observation UTC |\n| --- | ---: | --- |\n' + counts + '\n\n'
        'Earlier school observations retain their dates. Stage 6 and later findings receive no completion credit here. '
        'All prior snapshots and the full previous report are retained in `ntu-sjtu-20261208/history/`.\n\n'
        '## Retained earlier checkpoints\n\n')
    (out_cohort / 'README.md').write_text(intro + (cohort / 'README.md').read_text())
    receipt = dict(recorded_at_utc=status['generated_at_utc'], terminal_progress_job=terminal,
        canonical_proofs=proofs, measured_sources={k: source_ref(measurements[k]) for k in RECONCILED},
        other_38_progress_raw_rows_unchanged=True, other_36_cohort_status_rows_unchanged=True,
        onboarding_source_unchanged=True, website_publication_unchanged=True, historical_snapshots_retained=True,
        original_report_hashes=original_hashes, tracked_rows=61,
        cohort_through_stage_5_before=32, accepted_progress_before=34, cohort_through_stage_5_after=36,
        remaining_schools=status['outstanding_schools'],
        counts={k: {field: rows[k][field] for field in ('pis', 'pis_with_papers', 'pi_paper_rows', 'unique_papers', 'student_rows', 'measured_at_utc')} for k in RECONCILED},
        applied_to_report_checkout=False)
    output_files = [progress / f for f in PROGRESS_FILES] + [out_cohort / f for f in ('status.json', 'status.csv', 'README.md')]
    receipt['generated_report_hashes'] = {str(p.relative_to(args.output)): digest(p) for p in output_files}
    dump(args.output / 'final-progress-receipt.json', receipt)
    assert all(digest(p) == h for p, h in original_hashes.items()), 'Reports changed concurrently; review the staged bundle.'
    for key in TARGETS:
        for name, signature in rows[key]['source_signatures'].items():
            path = Path(rows[key]['sources'][name])
            assert signature == ([path.stat().st_mtime_ns, path.stat().st_size] if path.is_file() else None), (key, 'canonical input changed while rendering', name)
    if args.apply:
        shutil.copytree(history, task_report / 'history')
        for path in output_files:
            destination = ROOT / 'reports/schools' / path.relative_to(args.output)
            shutil.copy2(path, destination)
        receipt['applied_to_report_checkout'] = True
        dump(args.output / 'final-progress-receipt.json', receipt)
        shutil.copy2(args.output / 'final-progress-receipt.json', task_report / 'final-progress-receipt.json')
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measurement-root', type=Path, required=True, help='Terminal progress-JOB directory containing ntu/ and sjtu/.')
    parser.add_argument('--job', required=True, help='Actual completed progress measurement Slurm job, not a producer job.')
    parser.add_argument('--verification', action='append', required=True, metavar='SCHOOL=PATH', help='Applied canonical delivery receipt or explicit independent canonical verification, once for each school.')
    parser.add_argument('--output', type=Path, required=True, help='New reviewable report bundle directory.')
    parser.add_argument('--apply', action='store_true', help='Install only report outputs after all validation passes.')
    main(parser.parse_args())
