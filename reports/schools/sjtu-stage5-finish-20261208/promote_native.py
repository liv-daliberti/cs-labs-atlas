"""Prepare/apply an immutable preimage-guarded delivery of the independently audited SJTU native package."""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess

if not __debug__:
    raise RuntimeError('Delivery guards require Python assertions enabled.')

source = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('school_web', source / 'tools/school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import overlay_root as O
import school_closeout as C

SCHOOL = 'sjtu'
SCIENTIFIC = {'census-overrides-school.json', 'pi-publication-lists.json'}
REVIEWED = SCIENTIFIC | {'audit-identity.json'}
OUTPUTS = {'pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
           'report.json', 'report.md', 'home-departments-school.json', 'census-faculty.json',
           'collection.json.gz', 'listings.json', 'census-report.md'}


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def target(name):
    return P.school_part(SCHOOL, 'derived') / name if name == 'report.md' else P.data(name, SCHOOL)


def private_target(name, overlay):
    layout = O.layout_of()
    registered = (P.school_part(SCHOOL, 'derived', root=overlay, layout=layout) / name
                  if name == 'report.md' else P.data(name, SCHOOL, root=overlay, layout=layout))
    if layout == 'school':
        registered_school = P.school_part(SCHOOL, 'derived', root=overlay, layout=layout).parent
        private_school = O.out_part(overlay, SCHOOL, 'derived', layout=layout).parent
        return private_school / registered.relative_to(registered_school)
    return registered


def strict(gates):
    return set(gates) == set(map(str, range(6))) and all(
        r['gate'] == 'pass' and r.get('open', 0) == 0
        and not any(r.get(k) for k in ('items', 'unwaived_items', 'waived_items', 'waiver'))
        for r in gates.values())


def promote(candidate, apply):
    assert P.overlay_main() is None, 'Canonical data routes required.'
    candidate = candidate.resolve()
    task = (P.SCRATCH / 'sjtu-stage5-finish-20261208').resolve()
    assert task in candidate.parents and re.fullmatch(r'native-[0-9]+', candidate.name)
    job = candidate.name.removeprefix('native-')
    status = subprocess.check_output(['sacct', '-n', '-P', '-j', job,
                                      '--format=JobIDRaw,State,ExitCode'], text=True)
    rows_status = [r.split('|') for r in status.splitlines() if r.split('|')[0] == job]
    assert len(rows_status) == 1 and rows_status[0][1:3] == ['COMPLETED', '0:0'], rows_status
    slurm = dict(job=job, state='COMPLETED', exit_code='0:0')
    seal = read(candidate / 'input-seal.json')
    native = read(candidate / 'output-receipt.json')
    preservation = read(candidate / 'preservation.json')
    ready = read(candidate / 'ready-for-final-identity-review.json')
    final = read(candidate / 'final-gates.json')
    manifest = read(candidate / 'native-output-manifest.json')
    assert seal['school'] == native['school'] == ready['school'] == final['school'] == SCHOOL
    assert seal['code_commit'] == native['code_commit'] == ready['native_producer_commit'] == final['native_producer_commit']
    assert native['canonical_unchanged'] and native['changed_inputs'] == []
    assert native['all_admitted_facts_preserved'] == preservation['all_admitted_facts_preserved'] is False
    assert native['literal_native_facts_preserved'] is False and not native['canonical_promotion']
    spec = importlib.util.spec_from_file_location('reconcile_native', Path(__file__).with_name('reconcile_native.py'))
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    reconciled = R.reconcile(candidate)
    assert reconciled == read(candidate / 'reconciliation.json')
    assert native['reconciliation_sha256'] == ready['reconciliation_sha256'] == final['reconciliation_sha256'] == sha(candidate / 'reconciliation.json')
    assert all(d['all_valid_admitted_facts_preserved'] and d['prior_observations_archived'] for d in (native, ready, final, reconciled))
    assert not any(d.get('unexplained_missing') for d in (native, ready, final, reconciled))
    assert all(ready[k] for k in ('source_batch_complete', 'canonical_unchanged',
                                 'all_valid_admitted_facts_preserved', 'prior_observations_archived',
                                 'no_non_audit_gate_findings'))
    assert final['all_0_to_5_pass'] and strict(final['gates'])
    assert final['exact_post_native_47_source_fingerprints_match']
    assert manifest == native['complete_native_outputs'] and set(manifest) == OUTPUTS
    overlay = Path(seal['overlay']).resolve()
    assert candidate in overlay.parents and Path(native['overlay']).resolve() == overlay
    controls = ['tools', 'atlas_cli', 'vendor', 'schools/sjtu.toml']
    changed_code = subprocess.check_output(['git', '-C', str(source), 'diff', '--name-only',
                                           seal['code_commit'], '--', *controls], text=True).splitlines()
    assert changed_code == [], ('Imported default runtime differs from producer', changed_code)
    assert Path(C.__file__).resolve().parents[1] == source, 'Unexpected imported delivery runtime.'
    expected = final['expected_reviewed_hashes']
    assert set(expected) == REVIEWED and set(seal['private_patches']) == SCIENTIFIC
    assert expected['audit-identity.json'] == '4051b6d7c81445c764435d89bab244d537e8c621469d3fe6c1c55a1c0b4df824'
    for name in REVIEWED:
        own = P.reviewed_path(name, SCHOOL, code=source)
        frozen = P.reviewed_path(name, SCHOOL, code=overlay)
        assert sha(own) == sha(frozen) == expected[name], ('Reviewed source changed', name)
        if name in SCIENTIFIC:
            assert expected[name] == seal['private_patches'][name]['sha256']
    audit = read(P.reviewed_path('audit-identity.json', SCHOOL, code=source))
    assert audit['worker'] == 'codex-sjtu-stage5-finish-1208'
    assert audit['reviewer'] == 'codex-sjtu-final-review-1208' and audit['reviewer'] != audit['worker']
    assert len(audit['sample']) == len(audit['verdicts']) == 47 and audit['n'] == 50
    assert all(v['verdict'] == 'pass' for v in audit['verdicts'])
    expected_paths = {str(P.data(n, SCHOOL)): digest for n, digest in expected.items()}
    specs = C.input_specs(SCHOOL)
    for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
                 'report.json', 'census-faculty.json'):
        specs[str(P.data(name, SCHOOL))] = dict(content=True)

    def normalized(path):
        p = Path(path)
        if p.name == SCHOOL + '.toml' and ('job-code-' in path or 'atlas-code-' in path):
            return P.SCHOOL_CONFIGS / (SCHOOL + '.toml')
        return p

    normalized_inputs = {}
    for name, fingerprint in seal['canonical_inputs'].items():
        key = str(normalized(name))
        assert key not in normalized_inputs or normalized_inputs[key] == fingerprint
        normalized_inputs[key] = fingerprint
    assert set(specs) <= set(normalized_inputs), 'Input registration changed since producer.'
    for name, fingerprint in seal['canonical_inputs'].items():
        p = normalized(name)
        content = specs.get(str(p), {}).get('content', 'sha256' in (fingerprint or {}))
        current = C.fingerprint(p, content)
        wanted = expected_paths.get(str(p))
        if wanted:
            landed = current is not None and current.get('sha256') == wanted
            assert landed if apply else landed or current == fingerprint, ('Source decision not exact/landed', p)
        else:
            assert current == fingerprint, ('Canonical input changed since producer', p)
    rows, unique = [], {}
    for name, item in manifest.items():
        dst = target(name)
        before = seal['canonical_output_preimages'][name]
        assert str(dst) == before['path'] and not dst.is_symlink()
        src = Path(item['path'])
        assert not src.is_symlink() and overlay in src.resolve().parents
        assert src.resolve() == private_target(name, overlay).resolve()
        assert C.fingerprint(src) == item['fingerprint'], ('Native output changed', src)
        assert C.fingerprint(dst) == before['fingerprint'], ('Canonical output preimage changed', dst)
        if item['fingerprint'] is None:
            assert before['fingerprint'] is None, ('Native output unexpectedly absent', name)
            continue
        row = dict(name=name, source=str(src.resolve()), destination=str(dst),
                   before=before['fingerprint'], after=item['fingerprint'])
        rows.append(row)
        physical = str(dst.resolve())
        if physical in unique:
            assert all(row[k] == unique[physical][k] for k in ('source', 'before', 'after')), ('Conflicting aliases', name)
        else:
            unique[physical] = row
    fact_spec = importlib.util.spec_from_file_location(
        'positive_facts', source / 'reports/schools/seu-stage5-close-20261208/positive_facts.py')
    F = importlib.util.module_from_spec(fact_spec)
    fact_spec.loader.exec_module(F)
    for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
        assert C.fingerprint(candidate / 'admitted' / name) == seal['canonical_output_preimages'][name]['fingerprint']
    before_facts = F.facts(candidate / 'admitted')
    after_facts = F.facts(Path(manifest['pis.json']['path']).parent)
    assert read(candidate / 'admitted-positive-facts.json') == {k: sorted(v) for k, v in before_facts.items()}
    missing = {k: sorted(v - after_facts[k]) for k, v in before_facts.items() if v - after_facts[k]}
    assert missing == preservation['missing'] == reconciled['literal_missing']
    assert reconciled['unexplained_missing'] == {}
    assert preservation['before'] == {k: len(v) for k, v in before_facts.items()}
    assert preservation['after'] == {k: len(v) for k, v in after_facts.items()}
    checks = dict(school=SCHOOL, candidate=str(candidate), producer_commit=seal['code_commit'],
                  producer_slurm=slurm, source_contract_sha256=expected_paths,
                  signed_identity_audit_sha256=expected['audit-identity.json'],
                  runtime_core_differences=changed_code, promotion_helper_sha256=sha(__file__),
                  receipt_sha256={name: sha(candidate / name) for name in (
                      'input-seal.json', 'output-receipt.json', 'native-output-manifest.json',
                      'preservation.json', 'reconciliation.json', 'final-gates.json', 'ready-for-final-identity-review.json')},
                  fact_counts_before=preservation['before'], fact_counts_after=preservation['after'],
                  complete_admitted_facts_rechecked=True, literal_native_facts_preserved=False,
                  all_valid_admitted_facts_preserved=True, prior_observations_archived=True,
                  unexplained_missing={}, literal_missing=missing,
                  reviewed_transition_receipt_hashes=reconciled['independent_review_receipt_hashes'],
                  final_private_gates=final['gates'])
    output = task / 'promotion'
    output.mkdir(exist_ok=True)
    destination = output / ('applied.json' if apply else 'plan.json')
    assert not destination.exists(), destination
    uniques = list(unique.values())
    payload = dict(recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), applied=apply,
                   rows=rows, unique_rows=uniques, checks=checks)
    if apply:
        plan = read(output / 'plan.json')
        assert plan['rows'] == rows and plan['unique_rows'] == uniques and plan['checks'] == checks, 'Frozen delivery plan changed.'
        # Every guard and alias collision check completes before the first output write.
        for row in uniques:
            dst = Path(row['destination'])
            assert C.fingerprint(dst) == row['before'] and C.fingerprint(row['source']) == row['after']
            assert not (output / 'before' / row['name']).exists()
            assert not dst.with_name(dst.name + '.sjtu-stage5-delivery-1208').exists()
        for row in uniques:
            backup = output / 'before' / row['name']
            backup.parent.mkdir(parents=True, exist_ok=True)
            if row['before'] is not None:
                shutil.copy2(row['destination'], backup)
                assert C.fingerprint(backup) == row['before']
        for row in uniques:
            dst = Path(row['destination'])
            if row['before'] == row['after']:
                continue
            temporary = dst.with_name(dst.name + '.sjtu-stage5-delivery-1208')
            shutil.copyfile(row['source'], temporary)
            temporary.replace(dst)
            assert C.fingerprint(dst) == row['after']
        import stage_gate as G
        gates = {str(i): G.evaluate(SCHOOL, str(i)) for i in range(6)}
        payload.update(canonical_gates=gates,
                       post_install_hashes={row['destination']: C.fingerprint(row['destination']) for row in uniques})
        assert strict(gates), gates
    destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')
    print(destination, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--plan', action='store_true')
    action.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    promote(args.candidate, args.apply)
