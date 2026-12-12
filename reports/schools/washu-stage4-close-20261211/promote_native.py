"""Prepare and apply an independently approved exact WashU native delivery.

The default writes a concrete read-only plan. Application requires the exact
plan reviewed independently, landed reviewed-source postimages, immutable native
and inspection receipts, prior output preimages, durable backups and rollback.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import tomllib


def sha(path):
    path = Path(path)
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_bytes())


def ref(path):
    path = Path(path).resolve()
    digest = sha(path)
    assert digest, str(path)
    return dict(path=str(path), sha256=digest)


def checked(item):
    assert sha(item['path']) == item['sha256'], item
    return Path(item['path'])


def write(path, value):
    with Path(path).open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def sync_directory(path):
    descriptor = os.open(str(path), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def strict_gates(gates):
    assert set(gates) == set(map(str, range(6)))
    assert all(g['gate'] == 'pass' and g['open'] == 0 and g.get('waiver') is None
               and all(g.get(k) == [] for k in ('items', 'unwaived_items', 'waived_items'))
               for g in gates.values())


def terminal(job):
    assert str(job).isdigit()
    raw = subprocess.check_output(['sacct', '-n', '-P', '-j', str(job),
                                   '--format=JobIDRaw,State,ExitCode'], text=True)
    rows = [line.split('|')[:3] for line in raw.splitlines() if line.split('|')[0] == str(job)]
    assert rows == [[str(job), 'COMPLETED', '0:0']], rows
    return dict(job=str(job), state='COMPLETED', exit_code='0:0')


def git_code(inspection, source):
    commit = inspection['inspection_commit']
    assert len(commit) == 40 and all(c in '0123456789abcdef' for c in commit)
    subprocess.run(['git', '-C', str(source), 'merge-base', '--is-ancestor', commit, 'HEAD'], check=True)
    for name, relative in (
            ('checker', 'reports/schools/washu-stage4-close-20261211/inspect_native.py'),
            ('finite_equivalence_module', 'reports/schools/washu-stage4-close-20261211/finite_witness.py')):
        raw = subprocess.check_output(['git', '-C', str(source), 'show', commit + ':' + relative])
        assert hashlib.sha256(raw).hexdigest() == inspection[name]['sha256'], name


def bootstrap():
    source = Path(os.environ['CS_ATLAS_TOOLS']).resolve().parent
    runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    assert P.overlay_main() is None, 'Canonical delivery cannot run in a private overlay'
    common = Path(subprocess.check_output(['git', '-C', str(source), 'rev-parse', '--path-format=absolute', '--git-common-dir'], text=True).strip())
    assert Path(P.CODE).resolve() == common.parent.resolve(), 'Data root is not the canonical Git checkout'
    return P


def runtime_pins(plan, inspection, seal, P):
    """Accept only the reviewed exact TU Wien, UCSC, CISPA and ETH transitions."""
    bridge_ref = plan['evidence'].get('runtime_bridge')
    bridge = None
    if bridge_ref is not None:
        assert bridge_ref['sha256'] == 'f782b89f09f7bc7763c805ba219d2f3287689e6422c5b90f6de7d25bbf1b69d9'
        bridge = load(checked(bridge_ref))
        assert bridge['school'] == 'washu' and bridge['verdict'] == 'pass'
        assert bridge['reviewer'] == 'codex-og40-completion-20261211' != plan['worker']
        assert bridge['native_job'] == plan['native_job'] == '32839135'
        assert bridge['producer_commit'] == plan['producer_commit'] == '070526a2e9c4eb8567181c1716fac6b76017462e'
        assert bridge['input_seal'] == plan['evidence']['input_seal']
        assert bridge['relative_path'] == 'tools/listing_formats.py'
        assert bridge['before_sha256'] == inspection['stock_helper_sha256']['listing_formats.py']
        source = Path(P.TOOLS).resolve().parent
        for commit, key in ((plan['producer_commit'], 'before_sha256'),
                            (bridge['target_reference_commit'], 'after_sha256')):
            raw = subprocess.check_output(['git', '-C', str(source), 'show',
                                           commit + ':' + bridge['relative_path']])
            assert hashlib.sha256(raw).hexdigest() == bridge[key]
        subprocess.run(['git', '-C', str(source), 'merge-base', '--is-ancestor',
                        bridge['target_reference_commit'], 'HEAD'], check=True)
        charter = source / 'schools/washu.toml'
        assert sha(charter) == bridge['washu_charter_sha256']
        raw = subprocess.check_output(['git', '-C', str(source), 'show',
                                       plan['producer_commit'] + ':schools/washu.toml'])
        assert hashlib.sha256(raw).hexdigest() == bridge['washu_charter_sha256']
        alias = bridge['census_name_aliases_absent']
        assert seal['inputs'][alias] == dict(content=True, fingerprint=None)
        assert not Path(alias).exists()
        assert bridge['other_top_level_ast_nodes_identical'] is True
        assert bridge['dispatch_registry_keys_and_detectors_identical'] is True
        assert bridge['washu_reachable_ast_unchanged'] is True
        assert bridge['washu_explicit_formats'] == ['wu_teaser']
        assert bridge['reachable_washu_format_functions'] == ['_titles', 'clean', 'wu_teaser']
        assert len(bridge['actual_retained_parser_replays']) == 48
        assert all(row['identical'] is True for row in bridge['actual_retained_parser_replays'])
        profile = bridge['profile_format_transition']
        assert profile['relative_path'] == 'tools/profile_formats.py'
        assert profile['target_reference_commit'] == 'fd8bd2efc17b3dad42a4391a8d5c0c3cb4da34a0'
        assert profile['before_sha256'] == inspection['stock_helper_sha256']['profile_formats.py']
        for commit, key in ((plan['producer_commit'], 'before_sha256'),
                            (profile['target_reference_commit'], 'after_sha256')):
            raw = subprocess.check_output(['git', '-C', str(source), 'show',
                                           commit + ':' + profile['relative_path']])
            assert hashlib.sha256(raw).hexdigest() == profile[key]
        subprocess.run(['git', '-C', str(source), 'merge-base', '--is-ancestor',
                        profile['target_reference_commit'], 'HEAD'], check=True)
        assert profile['all_preexisting_top_level_ast_nodes_identical'] is True
        assert profile['only_appended_function'] == profile['only_added_registry_key'] == 'ucsc_soe_profile'
        assert profile['explicit_format_dispatch_unchanged'] is True
        formats = ['bu_profile_single', 'cityu_staff_profile', 'cuboulder_cs_profile',
                   'sfu_stat_profile', 'umn_personal_profile']
        assert profile['all_existing_registry_keys_unchanged'] == formats
        assert profile['washu_profile_evidence_configurations'] == []
        charter_config = tomllib.loads(charter.read_text())
        assert all(not dept.get('profile_evidence') for dept in charter_config.get('departments', []))
        assert profile['actual_washu_early_return_verified'] is True
        assert profile['profile_evidence_and_listing_rows_blobs_unchanged'] is True
        replays = profile['actual_preexisting_format_replays']
        assert len(replays) == 240 and all(row['identical'] is True for row in replays)
        assert {(row['source_sha256'], row['format']) for row in replays} == {
            (row['sha256'], fmt) for row in bridge['actual_retained_parser_replays'] for fmt in formats}
        extension = bridge['listing_registration_transition']
        assert extension['relative_path'] == 'tools/listing_formats.py'
        assert extension['target_reference_commit'] == '92d9b68d81039c8737f1887e7a6c7ebb71ec8990'
        assert extension['before_sha256'] == bridge['after_sha256']
        for commit, key in ((profile['target_reference_commit'], 'before_sha256'),
                            (extension['target_reference_commit'], 'after_sha256')):
            raw = subprocess.check_output(['git', '-C', str(source), 'show',
                                           commit + ':' + extension['relative_path']])
            assert hashlib.sha256(raw).hexdigest() == extension[key]
        subprocess.run(['git', '-C', str(source), 'merge-base', '--is-ancestor',
                        extension['target_reference_commit'], 'HEAD'], check=True)
        assert extension['all_preexisting_top_level_ast_nodes_identical'] is True
        additions = ['cispa_faculty_wp2016', 'cispa_faculty_cards',
                     'cispa_gallery_2019', 'cispa_people_any']
        assert extension['only_appended_functions'] == extension['only_added_registry_keys'] == additions
        assert extension['appended_detector_pattern'] == '(?!)'
        assert extension['old_registry_order_keys_and_detectors_identical'] is True
        assert extension['no_function_definition_side_effects'] is True
        replays = extension['actual_retained_parser_replays']
        assert len(replays) == 48 and all(row['explicit_identical'] is True
                                        and row['autodetection_identical'] is True for row in replays)
        assert {(row['source_sha256'], row['table']) for row in replays} == {
            (row['sha256'], row['table']) for row in bridge['actual_retained_parser_replays']}
        eth = bridge['listing_eth_transition']
        assert eth['relative_path'] == 'tools/listing_formats.py'
        assert eth['target_reference_commit'] == '5e289f8b1b9ed5b6445f8e20b51d3c5a5aa501b3'
        assert eth['before_sha256'] == extension['after_sha256']
        for commit, key in ((extension['target_reference_commit'], 'before_sha256'),
                            (eth['target_reference_commit'], 'after_sha256')):
            raw = subprocess.check_output(['git', '-C', str(source), 'show',
                                           commit + ':' + eth['relative_path']])
            assert hashlib.sha256(raw).hexdigest() == eth[key]
        subprocess.run(['git', '-C', str(source), 'merge-base', '--is-ancestor',
                        eth['target_reference_commit'], 'HEAD'], check=True)
        assert eth['changed_functions'] == ['eth_infk_h4', 'eth_infk_bold']
        assert eth['only_added_function'] == '_eth_role_text'
        assert eth['other_top_level_ast_nodes_identical'] is True
        assert eth['changed_function_signatures_identical'] is True
        assert eth['new_function_definition_side_effects'] is False
        assert eth['registry_order_keys_and_detectors_identical'] is True
        assert eth['washu_reachable_functions'] == ['_titles', 'clean', 'wu_teaser']
        assert eth['washu_reachable_ast_unchanged'] is True
        replays = eth['actual_retained_parser_replays']
        assert len(replays) == 48 and all(row['explicit_identical'] is True
                                        and row['autodetection_identical'] is True for row in replays)
        assert {(row['source_sha256'], row['table']) for row in replays} == {
            (row['sha256'], row['table']) for row in bridge['actual_retained_parser_replays']}
        assert bridge['all_other_scientific_runtime_hashes_exact'] is True
    for rel, digest in inspection['stock_helper_sha256'].items():
        expected = digest
        if bridge and rel == 'listing_formats.py':
            expected = bridge['listing_eth_transition']['after_sha256']
        elif bridge and rel == 'profile_formats.py':
            expected = bridge['profile_format_transition']['after_sha256']
        assert sha(P.TOOLS / rel) == expected, 'Scientific runtime changed: ' + rel


def validate_evidence(plan):
    P = bootstrap()
    import school_closeout as C
    import overlay_root as O
    import stage_audit as SA
    for item in plan['evidence'].values():
        checked(item)
    preparation = load(plan['evidence']['preparation']['path'])
    native = load(plan['evidence']['native']['path'])
    seal = load(plan['evidence']['input_seal']['path'])
    inspection = load(plan['evidence']['inspection']['path'])
    manifest = load(plan['evidence']['manifest']['path'])
    meta = load(Path(seal['view']) / '.overlay.json')
    assert P.data_layout() == meta['layout'] == 'school'
    assert Path(P.CODE).resolve() == Path(meta['main']).resolve()
    assert Path(P.school_dir('washu')).resolve().parent == Path(meta['schools_tree']).resolve()
    assert Path(P.HIERARCHY).resolve() == (Path(meta['main']) / 'hierarchy').resolve()
    assert plan['evidence']['scientific_plan'] == preparation['plan']
    assert plan['evidence']['scientific_review'] == preparation['review']
    assert inspection['scientific_plan'] == preparation['plan']
    assert inspection['scientific_review'] == preparation['review']
    assert inspection['bindings']['input-seal.json'] == plan['evidence']['input_seal']
    assert inspection['bindings']['native-output-manifest.json'] == plan['evidence']['manifest']
    assert inspection['bindings']['output-receipt.json'] == plan['evidence']['native']
    assert inspection['bindings']['preparation.json'] == plan['evidence']['preparation']
    assert preparation['private_only'] and preparation['canonical_unchanged']
    assert native['private_only'] and native['canonical_unchanged'] and native['verdict'] == 'pass'
    assert inspection['verdict'] == 'pass' and inspection['issues'] == []
    assert inspection['source_author'] != inspection['reviewer']
    assert inspection['reviewer'] != plan['worker']
    assert not inspection['missing_complete_lead_rows'] and not inspection['missing_complete_editions']
    assert not inspection['missing_complete_student_links'] and inspection['complete_student_json_unchanged']
    assert seal['code_commit'] == native['code_commit'] == inspection['code_commit'] == plan['producer_commit']
    assert terminal(plan['native_job']) == plan['native_accounting']
    assert terminal(inspection['inspection_job']) == plan['inspection_accounting']
    assert plan['native_job'] != inspection['inspection_job']
    assert Path(plan['evidence']['inspection']['path']).parent.name == 'inspection-' + inspection['inspection_job']
    git_code(inspection, Path(P.TOOLS).resolve().parent)
    runtime_pins(plan, inspection, seal, P)
    for item in inspection['bindings'].values():
        checked(item)
    for key in ('finite_equivalence_proposal',
                'finite_equivalence_review', 'reused_reconciliation_helper', 'new_claim_receipt',
                'retained_appointment_receipt', 'retained_change_receipt', 'audit_readiness', 'edition_fact_receipt'):
        checked(inspection[key])
    edition_facts = load(inspection['edition_fact_receipt']['path'])
    assert len(edition_facts) == inspection['new_edition_facts_checked']
    assert all(item['passed'] and any(source['exact_fact_supported'] for source in item['own_raw_source_records'])
               for item in edition_facts)
    contract = inspection['edition_serialization_contract']
    assert contract['fields'] == ['date', 'doi', 'oa', 'venue', 'work', 'year']
    assert contract['additionalProperties'] is False
    assert contract['native_producer_commit'] == plan['producer_commit']
    assert contract['papers_sha256'] == inspection['stock_helper_sha256']['pihier/papers.py']
    assert contract['reviewed_claims_sha256'] == inspection['stock_helper_sha256']['pihier/reviewed_claims.py']
    raw = subprocess.check_output(['git', '-C', str(Path(P.TOOLS).resolve().parent), 'show',
                                   plan['producer_commit'] + ':schemas/lab_papers.schema.json'])
    assert hashlib.sha256(raw).hexdigest() == contract['schema_sha256']
    assert inspection['checker']['sha256'] == plan['inspector_sha256']
    for item in manifest.values():
        assert sha(item['path']) == item['sha256']
    for path, digest in preparation['verified_source_files'].items():
        assert sha(path) == digest
    assert C.changed_inputs(seal) == [], 'Private native inputs changed'
    assert not O.verify(seal['view'], 'washu'), 'Canonical output baseline changed'
    strict_gates(native['gates'])
    strict_gates(inspection['gates'])
    doc = load(plan['evidence']['identity_audit']['path'])
    audits = load(inspection['audit_readiness']['path'])
    population = {name: row[0] for name, row in audits['identity']['population'].items()}
    assert doc['school'] == 'washu' and doc['cls'] == 'identity'
    assert doc['population'] == population and len(population) == 3
    assert set(doc['sample']) == set(population)
    assert doc['n'] == 50 and len(doc['verdicts']) == 3
    assert SA.sample_hash(doc['sample'], doc['population']) == doc['sample_hash']
    assert doc['reviewer'] and doc['reviewer'] != doc['worker']
    assert {row['name'] for row in doc['verdicts']} == set(population)
    assert all(row['verdict'] == 'pass' and row['reviewed_by'] == doc['reviewer']
               and row['seed'] == doc['seed'] and row['sample_hash'] == doc['sample_hash']
               for row in doc['verdicts'])
    for cls in ('excluded', 'homes', 'websites'):
        assert audits[cls]['findings'] == [], (cls, audits[cls]['findings'])
        assert SA.load('washu', cls) == audits[cls]['existing_document'], cls
        assert json.loads(json.dumps(SA.population('washu', cls))) == audits[cls]['population'], cls
    assert len(plan['outputs']) == len(manifest) == 11
    assert {target['name'] for target in plan['outputs']} == set(manifest)
    assert len({target['destination'] for target in plan['outputs']}) == 11
    meta = load(Path(seal['view']) / '.overlay.json')
    baseline = load(Path(seal['view']) / 'main-derived.sha256.json')
    physical_base = Path(meta['schools_tree']).parent
    for target in plan['outputs']:
        entry = manifest[target['name']]
        destination = P.data(target['name'], 'washu').resolve()
        assert target['destination'] == str(destination)
        assert target['source'] == entry['path'] and target['sha256'] == entry['sha256']
        assert target['prior_sha256'] == baseline.get(str(destination.relative_to(physical_base)))
        assert sha(target['source']) == target['sha256']
        assert sha(target['destination']) == target['prior_sha256'], target['name']
    assert len(plan['reviewed_sources']) == 2
    assert {item['name'] for item in plan['reviewed_sources']} == set(preparation['reviewed_outputs'])
    science = load(preparation['plan']['path'])
    assert plan.get('source_author', science['worker']) == science['worker']
    for item in plan['reviewed_sources']:
        original = preparation['reviewed_outputs'][item['name']]
        canonical = P.data(item['name'], 'washu').resolve()
        assert item['private_source'] == original['path'] and item['sha256'] == original['sha256']
        assert item['canonical'] == str(canonical)
        assert item['prior_sha256'] == next(digest for path, digest in science['preimages'].items() if Path(path).resolve() == canonical)
        assert sha(item['private_source']) == item['sha256']
        assert sha(item['canonical']) in (item['prior_sha256'], item['sha256'])
    audit_path = P.data('audit-identity.json', 'washu')
    assert sha(audit_path) in (None, plan['evidence']['identity_audit']['sha256'])
    return P, inspection


def make_plan(args):
    P = bootstrap()
    preparation = args.preparation.resolve()
    candidate = preparation.parent
    native_dir = candidate / ('native-' + args.native_job)
    prep = load(preparation)
    seal = load(native_dir / 'input-seal.json')
    manifest = load(native_dir / 'native-output-manifest.json')
    inspection = load(args.inspection)
    assert args.inspection.parent.name == 'inspection-' + inspection['inspection_job']
    assert len(manifest) == 11
    outputs = []
    meta = load(Path(seal['view']) / '.overlay.json')
    baseline = load(Path(seal['view']) / 'main-derived.sha256.json')
    physical_base = Path(meta['schools_tree']).parent
    for name, entry in manifest.items():
        destination = P.data(name, 'washu').resolve()
        key = str(destination.relative_to(physical_base))
        assert key in baseline or not destination.exists()
        outputs.append(dict(name=name, source=entry['path'], sha256=entry['sha256'],
                            destination=str(destination), prior_sha256=baseline.get(key)))
    assert len({t['destination'] for t in outputs}) == len(outputs)
    science = load(prep['plan']['path'])
    sources = []
    for name, entry in prep['reviewed_outputs'].items():
        destination = P.data(name, 'washu').resolve()
        old = next(digest for path, digest in science['preimages'].items() if Path(path).resolve() == destination)
        sources.append(dict(name=name, private_source=entry['path'], sha256=entry['sha256'],
                            canonical=str(destination), prior_sha256=old))
    evidence = {name: ref(path) for name, path in dict(preparation=preparation,
        input_seal=native_dir / 'input-seal.json', native=native_dir / 'output-receipt.json',
        manifest=native_dir / 'native-output-manifest.json', inspection=args.inspection,
        identity_audit=args.identity_audit, scientific_plan=prep['plan']['path'],
        scientific_review=prep['review']['path']).items()}
    if args.runtime_bridge is not None:
        evidence['runtime_bridge'] = ref(args.runtime_bridge)
    assert args.worker and args.worker.strip() == args.worker
    plan = dict(schema_version=1, school='washu', worker=args.worker,
                source_author=science['worker'],
                producer_commit=seal['code_commit'], native_job=args.native_job,
                native_accounting=terminal(args.native_job),
                inspection_accounting=terminal(inspection['inspection_job']),
                inspector_sha256=inspection['checker']['sha256'], evidence=evidence,
                reviewed_sources=sources, outputs=outputs,
                prior_identity_audit_sha256=None, canonical_writes=False,
                recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    validate_evidence(plan)
    assert not args.out.exists()
    write(args.out, plan)
    print(json.dumps(dict(plan=ref(args.out), outputs=len(outputs), canonical_writes=False)))


def replace_file(source, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix='.' + destination.name + '.washu-', dir=destination.parent)
    try:
        with os.fdopen(handle, 'wb') as stream, Path(source).open('rb') as incoming:
            shutil.copyfileobj(incoming, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        sync_directory(destination.parent)
    finally:
        if Path(temporary).exists():
            Path(temporary).unlink()


def apply_plan(args):
    assert sha(args.plan) == args.plan_sha256
    plan = load(args.plan)
    assert sha(args.review) == args.review_sha256
    review = load(args.review)
    assert review['school'] == plan['school'] == 'washu' and review['verdict'] == 'pass'
    assert review['canonical_promotion_approved'] is True
    assert review['reviewer'] and review['reviewer'] != plan['worker']
    assert review['reviewer'] != plan.get('source_author', plan['worker'])
    assert review['approved_plan'] == ref(args.plan)
    P, inspection = validate_evidence(plan)
    assert all(sha(item['canonical']) == item['sha256'] for item in plan['reviewed_sources']), 'Land the exact reviewed source postimages first'
    assert sha(P.data('audit-identity.json', 'washu')) == plan['evidence']['identity_audit']['sha256'], 'Land the exact independently signed identity audit first'
    assert not args.out.exists(), 'Retain previous applications and failures'
    args.out.mkdir()
    backups = args.out / 'backups'
    backups.mkdir()
    for target in plan['outputs']:
        backup = backups / target['name']
        assert sha(target['destination']) == target['prior_sha256']
        if target['prior_sha256'] is not None:
            shutil.copy2(target['destination'], backup)
            assert sha(backup) == target['prior_sha256']
            with backup.open('rb') as stream:
                os.fsync(stream.fileno())
    receipt = dict(school='washu', plan=ref(args.plan), independent_review=ref(args.review),
                   canonical_writes=False, status='backed_up', outputs=plan['outputs'])
    write(args.out / 'prepared.json', receipt)
    sync_directory(backups)
    sync_directory(args.out)
    written = []
    try:
        for target in plan['outputs']:
            assert sha(target['destination']) == target['prior_sha256']
            assert sha(target['source']) == target['sha256']
            written.append(target)
            replace_file(target['source'], target['destination'])
            assert sha(target['destination']) == target['sha256']
        import stage_gate as G
        import stage_audit as SA
        gates = {str(i): G.evaluate('washu', str(i)) for i in range(6)}
        strict_gates(gates)
        audit_findings = {cls: SA.findings('washu', cls)[0] for cls in ('excluded', 'homes', 'websites', 'identity')}
        assert not any(audit_findings.values()), audit_findings
        assert all(sha(t['destination']) == t['sha256'] for t in plan['outputs'])
        receipt.update(canonical_writes=True, status='complete', canonical_verified=True,
                       gates=gates, explicit_audit_findings=audit_findings,
                       counts=inspection['counts'], finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        write(args.out / 'receipt.json', receipt)
    except BaseException as error:
        recovery = []
        for target in reversed(written):
            try:
                if sha(target['destination']) == target['prior_sha256']:
                    recovery.append(dict(name=target['name'], restored=True, already_prior=True))
                    continue
                assert sha(target['destination']) == target['sha256']
                if target['prior_sha256'] is None:
                    Path(target['destination']).unlink()
                else:
                    replace_file(backups / target['name'], target['destination'])
                assert sha(target['destination']) == target['prior_sha256']
                recovery.append(dict(name=target['name'], restored=True))
            except BaseException as failure:
                recovery.append(dict(name=target['name'], restored=False, error=str(failure)))
        write(args.out / 'failure.json', dict(status='failed', error=str(error), recovery=recovery))
        raise
    print(json.dumps(dict(receipt=ref(args.out / 'receipt.json'), status='complete', canonical_verified=True)))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Delivery assertions must remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('plan')
    for name in ('preparation', 'inspection', 'identity-audit', 'out'):
        command.add_argument('--' + name, required=True, type=Path)
    command.add_argument('--native-job', required=True)
    command.add_argument('--worker', required=True,
                         help='Actual operator preparing this delivery; original scientific author is retained separately')
    command.add_argument('--runtime-bridge', type=Path)
    command = commands.add_parser('apply')
    for name in ('plan', 'review', 'out'):
        command.add_argument('--' + name, required=True, type=Path)
    command.add_argument('--plan-sha256', required=True)
    command.add_argument('--review-sha256', required=True)
    args = parser.parse_args()
    (make_plan if args.command == 'plan' else apply_plan)(args)
