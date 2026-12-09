"""Independently read back both canonical stage-five deliveries without rebuilding."""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess

if not __debug__:
    raise RuntimeError('Delivery verification requires assertions enabled.')

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_bootstrap')
import atlas_paths as P
import stage_audit as A
import stage_gate as G

spec = importlib.util.spec_from_file_location(
    'positive_facts', source / 'reports/schools/seu-stage5-close-20261208/positive_facts.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
NAMES = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json')
SIGNED_AUDITS = {
    'ntu': 'eb58bfc5758116e62c5fd6c797a08ea6242434e9a9f977ff390c96ab519b54b5',
    'sjtu': '4051b6d7c81445c764435d89bab244d537e8c621469d3fe6c1c55a1c0b4df824',
}


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def verify(key, candidate, job):
    task = (P.SCRATCH / (key + '-stage5-finish-20261208')).resolve()
    candidate = candidate.resolve()
    assert task in candidate.parents
    if key == 'sjtu':
        assert candidate.name == 'native-' + job
    status = subprocess.check_output(['sacct', '-n', '-P', '-j', job,
                                     '--format=JobIDRaw,State,ExitCode'], text=True)
    assert [r.split('|')[1:3] for r in status.splitlines()
            if r.split('|')[0] == job] == [['COMPLETED', '0:0']], status
    seal = read(candidate / 'input-seal.json')
    receipt = read(candidate / 'output-receipt.json')
    absent_targets = []
    selected_inspection = None
    producer = receipt['code_commit']
    assert producer == seal['code_commit']
    if key == 'ntu':
        assert receipt['input_seal_sha256'] == sha(candidate / 'input-seal.json')
        if candidate.name == 'native-04':
            assert job == '32790948'
        else:
            assert receipt['job_id'] == job and receipt['attempt'] == candidate.name
        applied_path = candidate / 'canonical-delivery/receipt.json'
        applied = read(applied_path)
        assert applied['applied'] and applied['canonical_verified']
        selected_inspection = runpy.run_path(str(Path(__file__).with_name('verify_inspection.py')))['verify'](
            source, candidate, applied, producer, job)
        delivered = [dict(name=name, destination=item['destination'], source=item['source'],
                          sha256=item['sha256'], prior_sha256=item['prior_sha256'],
                          backup=item['backup']) for name, item in applied['outputs'].items()]
        assert {r['name'] for r in delivered} == set(NAMES) | {
            'pi-works.sqlite', 'dblp-dump-persons-school.json.gz', 'dblp-dump-pages-school.json.gz'}
    else:
        applied_path = candidate.parent / 'promotion/applied.json'
        applied = read(applied_path)
        assert applied['applied']
        for name in ('input-seal.json', 'output-receipt.json', 'native-output-manifest.json'):
            assert applied['checks']['receipt_sha256'][name] == sha(candidate / name)
        assert receipt['complete_native_outputs'] == read(candidate / 'native-output-manifest.json')
        delivered = [dict(name=r['name'], destination=r['destination'], source=r['source'],
                          sha256=r['after']['sha256'],
                          prior_sha256=(r['before'] or {}).get('sha256'),
                          backup=str(applied_path.parent / 'before' / r['name']))
                     for r in applied['unique_rows']]
        def canonical_target(name):
            return (P.school_part(key, 'derived') / name if name == 'report.md'
                    else P.data(name, key))
        account = runpy.run_path(str(Path(__file__).with_name('account_targets.py')))['account']
        absent_targets = account(receipt['complete_native_outputs'],
                                 seal['canonical_output_preimages'], delivered,
                                 canonical_target, candidate)
    for row in delivered:
        expected_path = (P.school_part(key, 'derived') / 'report.md' if row['name'] == 'report.md'
                         else P.data(row['name'], key))
        assert Path(row['destination']).resolve() == expected_path.resolve()
        assert sha(row['destination']) == sha(row['source']) == row['sha256']
        assert candidate in Path(row['source']).resolve().parents
        if row['prior_sha256']:
            assert sha(row['backup']) == row['prior_sha256'], ('Original backup changed', key, row['name'])
    controls = ['tools', 'atlas_cli', 'vendor', 'schools/' + key + '.toml']
    if key == 'sjtu':
        controls.append('reports/schools/sjtu-stage5-finish-20261208/reconcile_native.py')
        controls.append('reports/schools/seu-stage5-close-20261208/positive_facts.py')
    assert not subprocess.check_output(['git', '-C', str(P.CODE), 'diff', '--name-only',
                                        producer, '--', *controls], text=True).strip()
    outputs = receipt['outputs'] if key == 'ntu' else receipt['complete_native_outputs']
    hashes = {}
    for name in NAMES:
        original = Path(outputs[name]['path'])
        expected = outputs[name].get('sha256', outputs[name].get('fingerprint', {}).get('sha256'))
        assert expected and sha(original) == expected
        canonical = P.data(name, key)
        assert sha(canonical) == expected, ('Canonical differs from exact producer output', key, name)
        hashes[name] = dict(path=str(canonical), sha256=expected)
    baseline = candidate / ('baseline' if key == 'ntu' else 'admitted')
    baseline_hashes = {}
    for name in NAMES:
        expected = (seal['baseline'][name]['sha256'] if key == 'ntu' else
                    seal['canonical_output_preimages'][name]['fingerprint']['sha256'])
        assert sha(baseline / name) == expected, ('Sealed original baseline changed', key, name)
        baseline_hashes[name] = expected
    old = F.facts(baseline)
    actual = F.facts(P.data('pis.json', key).parent)
    missing = {k: sorted(v - actual[k]) for k, v in old.items() if v - actual[k]}
    reconciled = None
    if key == 'sjtu':
        review_spec = importlib.util.spec_from_file_location(
            'reconcile_native', source / 'reports/schools/sjtu-stage5-finish-20261208/reconcile_native.py')
        R = importlib.util.module_from_spec(review_spec)
        review_spec.loader.exec_module(R)
        runpy.run_path(str(Path(__file__).with_name('recheck_evidence.py')))['recheck'](R)
        reconciled = R.reconcile(candidate)
        assert reconciled == read(candidate / 'reconciliation.json')
        assert reconciled['literal_missing'] == missing
        assert reconciled['all_valid_admitted_facts_preserved'] and reconciled['prior_observations_archived']
        assert reconciled['unexplained_missing'] == {}
        assert sha(candidate / 'reconciliation.json') == receipt['reconciliation_sha256']
        assert sha(candidate / 'reconciliation.json') == applied['checks']['receipt_sha256']['reconciliation.json']
    else:
        assert not missing, ('Prior admitted atomic facts require explicit resolution', key, missing)
    gates = {str(i): G.evaluate(key, str(i)) for i in range(6)}
    assert all(g['gate'] == 'pass' and g.get('open', 0) == 0 and not any(
        g.get(field) for field in ('items', 'unwaived_items', 'waived_items', 'waiver'))
        for g in gates.values()), gates
    audit_path = P.data('audit-identity.json', key)
    audit = read(audit_path)
    assert sha(audit_path) == SIGNED_AUDITS[key], 'Canonical audit differs from the exact independent review.'
    assert audit['worker'] != audit['reviewer'] and audit['reviewer'].strip()
    assert len(audit['verdicts']) == (50 if key == 'ntu' else 47)
    assert all(row['verdict'] == 'pass' for row in audit['verdicts'])
    findings, counts = A.findings(key, 'identity')
    assert not findings, findings
    if key == 'ntu':
        gong = [p for p in F.read(P.data('pis.json', key)) if p['pi'] == 'Gong Tiantian']
        assert len(gong) == 1
        assert not [r for r in F.read(P.data('lab_papers.jsonl.gz', key)) if r['pi'] == 'Gong Tiantian'], (
            'A new qualifying Gong paper requires retirement and independent re-review of the yield reason.')
    report = read(P.data('report.json', key))
    assert report['provenance']['code']['commit'] == producer
    return dict(school=key, canonical=True, candidate=str(candidate), producer_job=job,
                producer_state='COMPLETED', producer_exit_code='0:0', producer_commit=producer,
                all_0_to_5_pass=True, all_admitted_facts_preserved=not missing,
                literal_native_facts_preserved=not missing,
                all_valid_admitted_facts_preserved=True, prior_observations_archived=True,
                unexplained_missing={}, reviewed_conservation=reconciled, gates=gates,
                before={k: len(v) for k, v in old.items()},
                after={k: len(v) for k, v in actual.items()}, missing=missing,
                canonical_outputs=hashes, native_counts=report['counts'], identity_audit=counts,
                independently_signed_audit_sha256=sha(audit_path),
                sealed_baseline_hashes=baseline_hashes,
                input_seal_sha256=sha(candidate / 'input-seal.json'),
                output_receipt_sha256=sha(candidate / 'output-receipt.json'),
                applied_receipt=dict(path=str(applied_path), sha256=sha(applied_path)),
                all_delivery_targets_and_backups_verified=delivered,
                absent_native_delivery_targets_verified=absent_targets,
                selected_inspection=selected_inspection,
                source_audit_landing_commit=subprocess.check_output(
                    ['git', '-C', str(P.CODE), 'rev-parse', 'HEAD'], text=True).strip())


ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--school', action='append', choices=('ntu', 'sjtu'),
                help='Verify only selected schools; the default verifies both.')
ap.add_argument('--ntu-candidate', type=Path)
ap.add_argument('--ntu-job')
ap.add_argument('--sjtu-candidate', type=Path)
ap.add_argument('--sjtu-job')
ap.add_argument('--out', required=True, type=Path)
args = ap.parse_args()
assert P.overlay_main() is None
assert (P.SCRATCH.resolve() in args.out.resolve().parents) and not args.out.exists()
keys = args.school or ['ntu', 'sjtu']
assert len(keys) == len(set(keys)), 'Select each school only once.'
assert all(getattr(args, key + '_candidate') and getattr(args, key + '_job') for key in keys), (
    'Each selected school requires its exact candidate and successful producer job.')
results = {key: verify(key, getattr(args, key + '_candidate'), getattr(args, key + '_job'))
           for key in keys}
args.out.parent.mkdir(parents=True, exist_ok=True)
with args.out.open('x') as stream:
    stream.write(json.dumps(dict(recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                                canonical=True, all_0_to_5_pass=True,
                                all_admitted_facts_preserved=all(r['all_admitted_facts_preserved'] for r in results.values()),
                                all_valid_admitted_facts_preserved=True,
                                prior_observations_archived=True,
                                verified_schools=list(results), schools=results),
                            ensure_ascii=False, indent=2) + '\n')
print('CANONICAL_DELIVERIES_VERIFIED', ','.join(results), args.out, flush=True)
