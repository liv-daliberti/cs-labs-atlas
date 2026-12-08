"""Plan/apply the exact independently reviewed SEU native package after its sources land.

The supplemental review is stage-5 identity review, not a stage-9 paper audit.
Preparation of this helper does not authorize or perform promotion.
"""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

if not __debug__:
    raise RuntimeError('Promotion guards require Python assertions enabled.')

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import overlay_root as O
import school_closeout as C

SCHOOL = 'seu'
WORKER = 'codex-stage5-20261208'
PEOPLE = {'王红兵', '蒋嶷川', 'Chau Vincent', '邢方圆', '张金霞'}
SCIENTIFIC = {'census-overrides-school.json', 'identity-bindings-school.json',
              'pi-publication-lists.json', 'lab-coverage-reasons.json'}
AUDITS = {'excluded-unresolved-audit.json', 'audit-homes.json', 'audit-websites.json', 'audit-identity.json'}
OUTPUTS = {'pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json',
           'report.md', 'home-departments-school.json', 'census-faculty.json', 'collection.json.gz',
           'listings.json', 'census-report.md', 'dblp-dump-persons-school.json.gz'}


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


def hashed_receipt(item):
    assert isinstance(item, dict) and item.get('path') and item.get('sha256'), 'Missing exact source/review receipt'
    path = Path(item['path'])
    assert path.is_absolute() and path.is_file() and sha(path) == item['sha256'], ('Receipt changed', path)
    return dict(path=str(path), sha256=item['sha256'])


def supplemental_checks(supplement, candidate):
    assert supplement['school'] == SCHOOL and supplement['worker'] == WORKER
    assert supplement['verdict'] == 'pass'
    assert supplement['reviewer'].strip() and supplement['reviewer'] != supplement['worker']
    bindings = dict(candidate=str(candidate), input_seal_sha256=sha(candidate / 'input-seal.json'),
                    native_output_manifest_sha256=sha(candidate / 'native-output-manifest.json'),
                    output_receipt_sha256=sha(candidate / 'output-receipt.json'))
    assert all(supplement.get(k) == v for k, v in bindings.items()), 'Supplemental review is for another native build'
    cases = supplement['cases']
    assert len(cases) == len(PEOPLE) and {r['person'] for r in cases} == PEOPLE, 'Review exactly the five new bindings'
    receipts = []
    for case in cases:
        assert case['verdict'] == 'pass' and isinstance(case['limits'], str) and case['limits'].strip(), case['person']
        assert case['source_read_receipts'], ('No actual source/identity review', case['person'])
        receipts.extend(hashed_receipt(r) for r in case['source_read_receipts'])
        checks = case['native_admission_checks']
        assert checks['verdict'] == 'pass' and checks['failures'] == [], case['person']
        for key in ('all_new_claims_checked', 'all_dates_checked', 'all_raw_author_positions_checked'):
            assert checks[key] is True, (case['person'], key)
        mechanical = hashed_receipt(checks['receipt'])
        payload = read(mechanical['path'])
        assert payload['school'] == SCHOOL and all(payload.get(k) == v for k, v in bindings.items()), 'Mechanical receipt is for another native build'
        measured = payload['per_person'][case['person']]
        for key in ('verdict', 'failures', 'all_new_claims_checked', 'all_dates_checked', 'all_raw_author_positions_checked'):
            assert measured[key] == checks[key], ('Mechanical/reviewer check mismatch', case['person'], key)
        receipts.append(mechanical)
    # The independent reviewer attests complete mechanical claim/date/raw-position
    # checks, including explicitly held dispositions in the hashed receipts. Zero
    # native works is valid; no per-paper human accuracy verdict is invented.
    return dict(bindings=bindings, reviewer=supplement['reviewer'], reviewed_receipts=receipts)


def producer_status(job):
    result = subprocess.run(['sacct', '-n', '-P', '-j', job, '--format=JobIDRaw,State,ExitCode'],
                            capture_output=True, text=True, check=True)
    exact = [r.split('|') for r in result.stdout.splitlines() if r.split('|')[0] == job]
    assert len(exact) == 1 and exact[0][1:3] == ['COMPLETED', '0:0'], ('Producer not completed successfully', job, exact)
    return dict(job=job, state=exact[0][1], exit_code=exact[0][2])


def unique_rows(rows):
    unique = {}
    for row in rows:
        key = str(Path(row['destination']).resolve())
        prior = unique.get(key)
        if prior is not None:
            assert all(row[k] == prior[k] for k in ('source', 'before', 'after')), ('Conflicting output aliases', row)
        else:
            unique[key] = row
    return list(unique.values())


def independent_audit(path):
    audit = read(path)
    assert audit['reviewer'].strip() and audit['reviewer'] != audit['worker'], ('Non-independent audit', path)
    assert audit['verdicts'] and all(v['verdict'] == 'pass' for v in audit['verdicts']), ('Audit not passed', path)
    return audit


def promote(candidate, supplemental, apply):
    assert P.overlay_main() is None, 'Canonical data routes are required.'
    candidate, supplemental = candidate.resolve(), supplemental.resolve()
    task = (P.SCRATCH / 'seu-stage5-close-20261208').resolve()
    assert task in candidate.parents and re.fullmatch(r'broad-native-([0-9]+)', candidate.name)
    assert task in supplemental.parents
    job = candidate.name.removeprefix('broad-native-')
    slurm = producer_status(job)
    seal = read(candidate / 'input-seal.json')
    native = read(candidate / 'output-receipt.json')
    preservation = read(candidate / 'preservation.json')
    final = read(candidate / 'final-gates.json')
    ready = read(candidate / 'ready-for-final-identity-review.json')
    manifest = read(candidate / 'native-output-manifest.json')
    assert seal['school'] == native['school'] == ready['school'] == final['school'] == SCHOOL
    assert native['code_commit'] == ready['native_producer_commit'] == final['native_producer_commit'] == seal['code_commit']
    assert native['canonical_unchanged'] is True and native['changed_inputs'] == []
    assert native['all_admitted_facts_preserved'] is True and native['canonical_promotion'] is False
    assert all(ready[k] is True for k in ('source_batch_complete', 'canonical_unchanged',
               'all_admitted_facts_preserved', 'no_non_audit_gate_findings'))
    assert preservation['all_admitted_facts_preserved'] is True and preservation['missing'] == {}
    assert final['all_0_to_5_pass'] is True and set(final['gates']) == set(map(str, range(6)))
    for stage in range(6):
        gate = final['gates'][str(stage)]
        assert gate['gate'] == 'pass' and gate.get('open', 0) == 0, ('Final gate not strict pass', stage)
        assert not any(gate.get(k) for k in ('items', 'unwaived_items', 'waived_items', 'waiver')), ('Gate waiver/findings', stage)
    assert manifest == native['complete_native_outputs'] and set(manifest) == OUTPUTS
    overlay = Path(seal['overlay']).resolve()
    assert candidate in overlay.parents and Path(ready['overlay']).resolve() == overlay
    supplement = read(supplemental)
    supplemental_proof = supplemental_checks(supplement, candidate)

    source = Path(__file__).resolve().parents[3]
    cache_spec = importlib.util.spec_from_file_location('cache_preservation', source / 'reports/schools/seu-stage5-close-20261208/cache_preservation.py')
    cache = importlib.util.module_from_spec(cache_spec)
    cache_spec.loader.exec_module(cache)
    cache_patch = seal['private_cache_patch']
    cache_review_path = source / 'reports/schools/seu-stage5-close-20261208/dblp-materialization.json'
    assert sha(cache_review_path) == cache_patch['review_sha256']
    cache_review = read(cache_review_path)
    assert cache_patch['logical_name'] == cache.CACHE_NAME
    assert cache_review['packet'] == cache_patch['packet'] and cache_review['delta'] == cache_patch['delta']
    for ref in (cache_review['packet'], cache_review['delta']):
        hashed_receipt(ref)
    cache_before = target(cache.CACHE_NAME)
    cache_after = Path(manifest[cache.CACHE_NAME]['path'])
    assert sha(cache_before) == cache_review['canonical_before_sha256']
    assert sha(cache_after) == cache_review['packet']['sha256'] == cache_patch['private_sha256']
    cache_preservation = cache.verify(cache_before, cache_after, Path(cache_review['delta']['path']))
    assert cache_preservation == cache_patch['preservation']
    controls = ['tools', 'atlas_cli', 'vendor', 'schools',
                'reports/schools/seu-stage5-close-20261208/native_stage5.py',
                'reports/schools/seu-stage5-close-20261208/native_stage5.slurm',
                'reports/schools/seu-stage5-close-20261208/positive_facts.py',
                'reports/schools/seu-stage5-close-20261208/cache_preservation.py']
    changed_code = subprocess.check_output(['git', '-C', str(source), 'diff', '--name-only',
                                           seal['code_commit'], '--', *controls], text=True).splitlines()
    untracked_code = subprocess.check_output(['git', '-C', str(source), 'ls-files', '--others',
                                             '--exclude-standard', '--', *controls], text=True).splitlines()
    assert not changed_code and not untracked_code, ('Producer/gate code changed', changed_code, untracked_code)
    runtime = Path(C.__file__).resolve().parents[1]
    runtime_controls = ['tools', 'atlas_cli', 'vendor', 'schools']
    runtime_delta = subprocess.check_output(['git', '-C', str(runtime), 'diff', '--name-only',
                                            seal['code_commit'], '--', *runtime_controls], text=True).splitlines()
    runtime_untracked = subprocess.check_output(['git', '-C', str(runtime), 'ls-files', '--others',
                                                '--exclude-standard', '--', *runtime_controls], text=True).splitlines()
    assert not runtime_delta and not runtime_untracked, ('Actual imported runtime differs from producer', runtime_delta, runtime_untracked)
    assert sha(source / 'reports/schools/seu-stage5-close-20261208/repair-board.json') == seal['repair_board_sha256']
    patched = seal['private_patches_pending_current_independent_audit']
    assert set(patched) == SCIENTIFIC | {'audit-homes.json'}
    expected = {name: item['sha256'] for name, item in patched.items()}
    refreshed = final['expected_reviewed_hashes']
    assert SCIENTIFIC | {'audit-identity.json'} <= set(refreshed) <= SCIENTIFIC | AUDITS
    pending = read(candidate / 'pending-audits.json')
    audit_names = {'excluded_unresolved': 'excluded-unresolved-audit.json', 'homes': 'audit-homes.json',
                   'websites': 'audit-websites.json', 'identity': 'audit-identity.json'}
    for findings in pending.values():
        for finding in findings:
            cls = finding.split(' audit ', 1)[0]
            assert cls in audit_names and audit_names[cls] in refreshed, ('Missing refreshed audit hash', finding)
    for name in SCIENTIFIC:
        assert refreshed[name] == patched[name]['sha256'], ('Reviewed scientific source differs from producer', name)
    expected.update(refreshed)
    for name, digest in expected.items():
        original = P.data(name, SCHOOL, root=source, layout='split')
        private = P.data(name, SCHOOL, root=overlay, layout='split')
        assert sha(original) == sha(private) == digest, ('Reviewed source/audit changed', name)
        if name in AUDITS:
            independent_audit(original)
    expected_paths = {str(P.data(n, SCHOOL)): digest for n, digest in expected.items()}
    specs = C.input_specs(SCHOOL)
    # Audit refreshes are the only permitted post-producer input additions. Every
    # other optional/raw/shared source, including unchanged audits, stays sealed.
    def input_path(filename):
        path = Path(filename)
        if path.name == 'seu.toml' and ('job-code-' in filename or 'atlas-code-' in filename):
            return P.SCHOOL_CONFIGS / 'seu.toml'
        return path

    normalized_inputs = {}
    for filename, fingerprint in seal['canonical_inputs'].items():
        normalized = str(input_path(filename))
        assert normalized not in normalized_inputs or normalized_inputs[normalized] == fingerprint, ('Conflicting normalized input aliases', normalized)
        normalized_inputs[normalized] = fingerprint
    assert set(specs) <= set(normalized_inputs), 'Input registration changed since producer'
    for filename, original in seal['canonical_inputs'].items():
        path = input_path(filename)
        content = specs.get(str(path), {}).get('content', 'sha256' in (original or {}))
        current = C.fingerprint(path, content)
        desired = expected_paths.get(str(path))
        if desired:
            landed = current is not None and current.get('sha256') == desired
            assert landed if apply else (landed or current == original), ('Reviewed decision not landed/exact', path)
        else:
            assert current == original, ('Canonical input changed since producer', path)

    rows = []
    for name, item in manifest.items():
        dst = target(name)
        assert not dst.is_symlink(), ('Canonical output is a file symlink', dst)
        before = seal['canonical_output_preimages'][name]
        assert str(dst) == before['path']
        src = Path(item['path'])
        assert not src.is_symlink() and overlay in src.resolve().parents
        expected_src = private_target(name, overlay)
        assert src.resolve() == expected_src.resolve(), ('Wrong private native output route', name, src)
        assert C.fingerprint(src) == item['fingerprint'], ('Native output changed', src)
        assert C.fingerprint(dst) == before['fingerprint'], ('Canonical output changed', dst)
        # An absent optional native output cannot silently delete an old output.
        if item['fingerprint'] is None:
            assert before['fingerprint'] is None, ('Native output unexpectedly absent', name)
            continue
        rows.append(dict(name=name, source=str(src.resolve()), destination=str(dst),
                         before=before['fingerprint'], after=item['fingerprint']))
    unique = unique_rows(rows)  # Validate all aliases during plan, before any writes.
    fact_spec = importlib.util.spec_from_file_location('positive_facts', source / 'reports/schools/seu-stage5-close-20261208/positive_facts.py')
    facts = importlib.util.module_from_spec(fact_spec)
    fact_spec.loader.exec_module(facts)
    for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
        assert C.fingerprint(candidate / 'admitted' / name) == seal['canonical_output_preimages'][name]['fingerprint']
    baseline = facts.facts(candidate / 'admitted')
    assert read(candidate / 'admitted-positive-facts.json') == {k: sorted(v) for k, v in baseline.items()}
    actual = facts.facts(Path(manifest['pis.json']['path']).parent)
    missing = {k: sorted(v - actual[k]) for k, v in baseline.items() if v - actual[k]}
    assert not missing, ('Admitted positive facts lost', missing)
    assert preservation['before'] == {k: len(v) for k, v in baseline.items()}
    assert preservation['after'] == {k: len(v) for k, v in actual.items()}
    checks = dict(school=SCHOOL, candidate=str(candidate), producer_commit=seal['code_commit'], producer_slurm=slurm,
                  code_differences=changed_code, landed_reviewed_sha256=expected_paths,
                  runtime_code_differences=runtime_delta, promotion_helper_sha256=sha(__file__),
                  private_cache_patch=cache_patch, cache_preservation_rechecked=cache_preservation,
                  seal_sha256=sha(candidate / 'input-seal.json'), native_receipt_sha256=sha(candidate / 'output-receipt.json'),
                  native_output_manifest_sha256=sha(candidate / 'native-output-manifest.json'),
                  ready_receipt_sha256=sha(candidate / 'ready-for-final-identity-review.json'),
                  preservation_sha256=sha(candidate / 'preservation.json'), final_gates_sha256=sha(candidate / 'final-gates.json'),
                  signed_identity_audit_sha256=expected['audit-identity.json'], supplemental_review_sha256=sha(supplemental),
                  supplemental_proof=supplemental_proof, complete_admitted_facts_rechecked=True)
    output = task / 'promotion'
    destination = output / ('applied.json' if apply else 'plan.json')
    assert not destination.exists(), destination
    if apply:
        frozen = read(output / 'plan.json')
        assert rows == frozen['rows'] and unique == frozen['unique_rows'] and checks == frozen['checks'], 'Frozen delivery plan changed'
        # Finish every source/preimage/collision check before the first write.
        for row in unique:
            assert C.fingerprint(row['source']) == row['after']
            assert C.fingerprint(row['destination']) == row['before']
            assert not (output / 'before' / row['name']).exists()
            dst = Path(row['destination'])
            assert not dst.with_name(dst.name + '.seu-stage5-delivery-1208').exists()
        for row in unique:
            src, dst = Path(row['source']), Path(row['destination'])
            backup = output / 'before' / row['name']
            backup.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                shutil.copy2(dst, backup)
                assert C.fingerprint(backup) == row['before']
            temporary = dst.with_name(dst.name + '.seu-stage5-delivery-1208')
            shutil.copyfile(src, temporary)
            temporary.replace(dst)
            assert C.fingerprint(dst) == row['after']
    output.mkdir(exist_ok=True)
    destination.write_text(json.dumps(dict(recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                                          applied=apply, rows=rows, unique_rows=unique, checks=checks),
                                     ensure_ascii=False, indent=2) + '\n')
    print(destination, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--supplemental', required=True, type=Path)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--plan', action='store_true')
    action.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    promote(args.candidate, args.supplemental, args.apply)
