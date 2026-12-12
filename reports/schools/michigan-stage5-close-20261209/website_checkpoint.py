"""Verify an exact official-link checks append before reusing scientific outputs.

This is a metadata checkpoint, never a new scientific build or an approval.
Every other reviewed record, raw input, cache and scientific output must remain
exact. A separate reviewer must bind the complete runtime delta and actual API.
"""
import copy
import hashlib
import json
from pathlib import Path
import runpy


KIND = 'michigan_verified_official_link_checks_append_v1'
BASE_FILES = ('input-seal.json', 'output-receipt.json', 'native-output-manifest.json',
              'repair-board.json', 'consumed-raw-inputs.json', 'admitted-positive-facts.json',
              'preservation.json', 'gates.json')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def reference(path):
    return dict(path=str(Path(path).resolve()), sha256=sha(path))


def checked(item):
    require(reference(item['path']) == item, 'Checkpoint reference changed')
    return json.loads(Path(item['path']).read_text())


def exact_plan_delta(old, new):
    """Only one existing witness may be appended to Eytan's checks array."""
    require(len(old['operations']) == len(new['operations']), 'Checkpoint operation count changed')
    old_source = old['supplemental_website_repairs']['proposal']['path']
    new_source = new['supplemental_website_repairs']['proposal']['path']
    changed = []
    for before, after in zip(old['operations'], new['operations']):
        left, right = copy.deepcopy(before), copy.deepcopy(after)
        if left['layer'] == 'lab-websites.json':
            require(left['source'] == old_source and right['source'] == new_source,
                    'Checkpoint source provenance changed unexpectedly')
            left.pop('source')
            right.pop('source')
        old_record, new_record = left.pop('record'), right.pop('record')
        require(left == right, 'Checkpoint changed an operation outside its record')
        if old_record == new_record:
            continue
        require(before['layer'] == 'lab-websites.json' and old_record['pi'] == 'Eytan Adar',
                'Checkpoint changed another scientific record')
        old_record, new_record = copy.deepcopy(old_record), copy.deepcopy(new_record)
        old_checks, new_checks = old_record.pop('checks'), new_record.pop('checks')
        require(old_record == new_record, 'Checkpoint changed website facts beyond discovery checks')
        witness = old_record.get('official_link_evidence') or []
        require(len(witness) == 1 and new_checks == old_checks + witness,
                'Checkpoint must append only the existing official-link witness')
        from lab_websites import official_check
        require(official_check(witness[0], old_record['url']), 'Checkpoint witness fails stock official-link check')
        changed.append(old_record['pi'])
    require(changed == ['Eytan Adar'], 'Checkpoint requires exactly one Eytan discovery append')
    require(old['scientific_preimage_sha256'] == new['scientific_preimage_sha256']
            and old['source_cases'] == new['source_cases'] and old['new_layers'] == new['new_layers'],
            'Checkpoint changed scientific scopes, layers or baseline')
    return changed


def runtime_delta(old, new):
    return {name: dict(before=old.get(name), after=new.get(name)) for name in sorted(old.keys() | new.keys())
            if old.get(name) != new.get(name)}


def verify(approval_ref, board, raw, source):
    approval = checked(approval_ref)
    require(approval['kind'] == KIND and approval['verdict'] == 'pass', 'Checkpoint is not independently accepted')
    require(approval['reviewer'] not in set(board['source_workers']) | {'codex-mi-uestc-finish-1211'},
            'Checkpoint reviewer is a source worker')
    require(approval['scientific_builders_do_not_consume_lab_websites'] is True
            and approval['runtime_changes_do_not_affect_checkpoint_science'] is True,
            'Checkpoint dependencies have not been independently reviewed')
    base = Path(approval['base_candidate']).resolve()
    require(set(approval['base_refs']) == set(BASE_FILES), 'Checkpoint base receipts incomplete')
    documents = {}
    for name in BASE_FILES:
        require(approval['base_refs'][name] == reference(base / name), 'Checkpoint base receipt changed')
        documents[name] = checked(approval['base_refs'][name])
    seal, original = documents['input-seal.json'], documents['output-receipt.json']
    old_board = documents['repair-board.json']
    comparison = checked(approval['base_comparison'])
    require(comparison['candidate'] == str(base)
            and comparison['native_job'] == dict(job=base.name.removeprefix('native-'), state='COMPLETED', exit_code='0:0')
            and comparison['native_producer_commit'] == seal['code_commit'] == original['code_commit'],
            'Checkpoint base lacks genuine completed native provenance')
    require(original['canonical_unchanged'] and original['changed_inputs'] == [], 'Checkpoint base changed canonical inputs')
    for name, key in [('input-seal.json', 'input_seal_sha256'), ('output-receipt.json', 'output_receipt_sha256'),
                      ('native-output-manifest.json', 'native_output_manifest_sha256'), ('repair-board.json', 'repair_board_sha256')]:
        require(comparison[key] == approval['base_refs'][name]['sha256'], 'Checkpoint comparison binds another base')
    require(approval['new_source_plan'] == board['source_plan'] and approval['new_private_store'] == board['private_store'],
            'Checkpoint approval binds another source plan or API store')
    api = checked(approval['actual_private_api_review'])
    require(api['verdict'] == 'pass' and api['reviewer'] == approval['reviewer']
            and api['plan'] == board['source_plan'] and api['private_source_store'] == board['private_store']
            and api['all268_actual_records_and_preimages_verified'] is True,
            'Checkpoint lacks actual complete independent API/preimage acceptance')
    require(api['private_application'] in board['receipts'], 'Checkpoint board does not bind its actual API receipt')
    application = checked(api['private_application'])
    require(application['plan'] == board['source_plan'] and len(application['operations']) == 268
            and application['canonical_scientific_writes'] is False
            and str(Path(application['target']).resolve()) == board['private_store']['path'],
            'Checkpoint actual private API application differs from its source plan')
    old_plan, new_plan = checked(old_board['source_plan']), checked(board['source_plan'])
    require(len(new_plan['operations']) == 268, 'Checkpoint is outside the exact reviewed batch')
    changed = exact_plan_delta(old_plan, new_plan)
    left, right = old_board['private_reviewed_sha256'], board['private_reviewed_sha256']
    require(set(left) == set(right) and {n for n in left if left[n] != right[n]} == {'lab-websites.json'},
            'Checkpoint changed another consumed reviewed layer')
    previous_raw = documents['consumed-raw-inputs.json']
    fields = ('canonical', 'canonical_contents', 'consumed_contents', 'reviewed_cache_replacement')
    require(set(previous_raw) == set(raw) and all(all(previous_raw[n][f] == raw[n][f] for f in fields) for n in raw),
            'Checkpoint changed consumed raw science or caches')
    differences = runtime_delta(old_board['runtime_sha256'], board['runtime_sha256'])
    require(approval['approved_runtime_differences'] == differences, 'Checkpoint runtime delta is not exactly reviewed')
    critical = ('tools/census_build.py', 'tools/pi_hierarchy.py', 'tools/home_departments_school.py',
                'tools/period_proofs.py', 'tools/census_overrides.py', 'tools/source_role_corrections.py',
                'tools/lab_websites.py')
    require(not any(name in critical or name.startswith('tools/pihier/') for name in differences),
            'Checkpoint scientific or stock website consumer changed')
    sealer = runpy.run_path(str(Path(__file__).with_name('seal_private_plan.py')))
    sealer['verify_runtime'](board['runtime_sha256'], source)
    manifest = documents['native-output-manifest.json']
    require(manifest == original['complete_native_outputs'] and len(manifest) == 14, 'Checkpoint scientific output inventory changed')
    import school_closeout as C
    for item in manifest.values():
        path = Path(item['path'])
        require(base / 'overlay' in path.resolve().parents and not path.is_symlink(), 'Checkpoint output escapes base overlay')
        require(C.fingerprint(path) == item['fingerprint'], 'Checkpoint scientific output bytes changed')
    return dict(kind=KIND, approval=approval_ref, base_candidate=str(base),
        base_refs=approval['base_refs'], base_comparison=approval['base_comparison'],
        original_scientific_producer_commit=seal['code_commit'], new_source_plan=board['source_plan'],
        new_private_store=board['private_store'], changed_people=changed,
        approved_runtime_differences=differences,
        scientific_output_fingerprints={n: item['fingerprint'] for n, item in manifest.items()},
        full_scientific_build_executed=False)
