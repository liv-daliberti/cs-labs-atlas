"""Delivery must stop before writes on stale inputs or failed independent audits."""
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3

import pytest


def website_repair_fixture(tmp_path, extra_field=None):
    root = Path(__file__).resolve().parents[1]
    helper = runpy.run_path(str(root / 'reports/schools/mi-uestc-delivery-20261211/michigan-websites/repairs.py'))
    original = tmp_path / 'original.html'
    original.write_text('<title>Ada Lab</title><h1>Ada Lab</h1>')
    digest = hashlib.sha256(original.read_bytes()).hexdigest()
    before = dict(pi='Ada Example', url='https://ada.example/', sha256=digest, kind='pi_homepage',
                  reason_code='pi_homepage_only_no_lab_site', reason='Selected homepage')
    records = [before] + [dict(pi=f'Reason {i}', reason_code='profile_only_no_homepage') for i in range(380)]
    rows = [(i, 0, i, None, None, record) for i, record in enumerate(records)]

    def write(name, value):
        path = tmp_path / name
        path.write_text(json.dumps(value))
        return helper['reference'](path)

    cases = [dict(person=record['pi'], before=dict(id=i, container=0, entry_key=None, record=record),
                  source_available=i == 0,
                  source=dict(original=str(original)) if i == 0 else None, title='Ada Lab')
             for i, record in enumerate(records)]
    inventory = write('inventory.json', dict(cases=cases))
    policy = write('policy.json', dict(verdict='pass'))
    after = dict(before, kind='lab_site', reason_code='lab_site', reason='Captured lab/group website.',
                 classification_source_review=dict(reviewed_by='worker', source_sha256=digest,
                     source_url=before['url'], literal_title='Ada Lab', why='Actual lab title'))
    if extra_field:
        after[extra_field] = 'unreviewed scientific change'
    proposal = write('proposal.json', dict(schema_version=1, school='michigan', source_worker='worker',
        inventory=inventory, classification_policy_review=policy, source_cases=cases,
        operations=[dict(layer='lab-websites.json', entry_key=None, container=0, before_id=0,
                         before_record=before, record=after, note='Exact kind correction')]))
    review = write('review.json', dict(verdict='pass', reviewer='independent', accepted_proposal=proposal,
        whole_class_inventory=inventory, cases={'Ada Example': dict(verdict='pass')}))
    return helper['reviewed_repairs'], proposal, review, rows, original


@pytest.mark.parametrize('field', ['url', 'pi', 'orcid', 'students'])
def test_website_kind_review_cannot_authorize_unrelated_scientific_changes(tmp_path, field):
    check, proposal, review, rows, _ = website_repair_fixture(tmp_path, field)
    with pytest.raises(ValueError, match='changed ownership, URL, source, coverage, member or paper facts'):
        check(proposal['path'], review['path'], None, ['worker'], lambda *a, **kw: rows)


def test_website_review_requires_all_prior_rows_and_original_bytes(tmp_path):
    check, proposal, review, rows, original = website_repair_fixture(tmp_path)
    operations, _, _ = check(proposal['path'], review['path'], None, ['worker'], lambda *a, **kw: rows)
    assert len(operations) == 1
    with pytest.raises(ValueError, match='complete existing register'):
        check(proposal['path'], review['path'], None, ['worker'], lambda *a, **kw: rows[:-1])
    original.write_text('changed source after independent review')
    with pytest.raises(ValueError, match='Original website bytes changed'):
        check(proposal['path'], review['path'], None, ['worker'], lambda *a, **kw: rows)


def test_website_class_uses_exact_effective_state_after_prior_approved_operations(tmp_path):
    check, proposal_ref, review_ref, rows, _ = website_repair_fixture(tmp_path)

    def write(name, value):
        path = tmp_path / name
        path.write_text(json.dumps(value))
        return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    proposal = json.loads(Path(proposal_ref['path']).read_text())
    review = json.loads(Path(review_ref['path']).read_text())
    inventory = json.loads(Path(proposal['inventory']['path']).read_text())
    old = rows[1][5]
    replacement = dict(old, reason='Existing earlier source correction')
    prior_ops = [dict(layer='lab-websites.json', before_id=1, entry_key=None,
                      before_record=old, record=replacement)]
    prior_plan = write('prior-plan.json', dict(operations=prior_ops))
    application = dict(plan=prior_plan, canonical_scientific_writes=False,
                       operations=[dict(layer='lab-websites.json', entry_key=None, superseded_id=1, evidence_id=900)])
    application_ref = write('prior-application.json', application)
    store = tmp_path / 'prior-private-store'
    store.write_text('Immutable prior store fingerprint fixture')
    store_ref = dict(path=str(store), sha256=hashlib.sha256(store.read_bytes()).hexdigest())
    accepted = dict(verdict='pass', plan=prior_plan, private_application=application_ref, private_source_store=store_ref)
    inventory['cases'][1]['before'].update(id=900, record=replacement)
    inventory_ref = write('inventory.json', inventory)
    proposal.update(inventory=inventory_ref, baseline_store=store_ref, prior_approved_plan=prior_plan,
                    prior_private_application=application_ref,
                    prior_application_independent_review=write('prior-review.json', accepted))
    proposal_ref = write('proposal.json', proposal)
    review.update(accepted_proposal=proposal_ref, whole_class_inventory=inventory_ref)
    review_ref = write('review.json', review)
    operations, _, _ = check(proposal_ref['path'], review_ref['path'], None, ['worker'],
                              lambda *a, **kw: rows, prior_operations=prior_ops)
    assert operations[0]['before_id'] == 0  # the later operation keeps its original replay preimage
    application['operations'][0]['evidence_id'] = 901
    application_ref = write('prior-application.json', application)
    accepted['private_application'] = application_ref
    proposal.update(prior_private_application=application_ref,
                    prior_application_independent_review=write('prior-review.json', accepted))
    proposal_ref = write('proposal.json', proposal)
    review['accepted_proposal'] = proposal_ref
    review_ref = write('review.json', review)
    with pytest.raises(ValueError, match='Website inventory preimage changed'):
        check(proposal_ref['path'], review_ref['path'], None, ['worker'],
              lambda *a, **kw: rows, prior_operations=prior_ops)


@pytest.fixture
def delivery(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv('CS_ATLAS_TOOLS', str(root / 'tools'))
    path = root / 'reports/schools/michigan-stage5-close-20261209/promote_native.py'
    spec = importlib.util.spec_from_file_location('michigan_delivery_guards_fixture', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def passed_audit():
    return dict(school='michigan', worker='source-worker', workers=['source-worker', 'prior-worker'],
                reviewer='independent-reviewer', n=50, seed='fixed-seed',
                population={'PI A': 'old-fingerprint', 'PI B': 'unchanged'},
                sample=['PI A', 'PI B'],
                verdicts=[dict(name=name, verdict='pass') for name in ['PI A', 'PI B']])


def test_full_audit_documents_cross_process_without_single_argument_size_limit(delivery):
    document = dict(websites=dict(notes='Literal retained source evidence. ' * 14000,
                                 verdict='pass', population={'具名教授': 'exact fingerprint'}))
    assert len(json.dumps(document).encode()) > 128 * 1024
    result = delivery.json_child('import json,sys; print(json.dumps(json.load(sys.stdin)))',
                                 document, dict(os.environ))
    assert json.loads(result) == document


def test_checkpoint_uses_exact_retained_native_runtime_and_rejects_mutation(delivery, tmp_path):
    candidate = tmp_path / 'native-123'
    candidate.mkdir()
    producer = tmp_path / 'job-code-123'
    producer.mkdir()
    pinned = producer / 'scientific_runtime.py'
    pinned.write_text('original scientific producer')
    board = dict(runtime_sha256={'scientific_runtime.py': delivery.sha(pinned)})
    assert delivery.checkpoint_source(candidate, board) == producer
    pinned.write_text('changed producer after native seal')
    with pytest.raises(ValueError, match='Native runtime differs'):
        delivery.checkpoint_source(candidate, board)


def test_real_api_preserves_fifty_tied_excluded_slots_and_old_records(delivery, tmp_path, monkeypatch):
    evidence = delivery.E
    root, stores = tmp_path / 'code', tmp_path / 'stores'
    (root / 'hierarchy').mkdir(parents=True)
    folder = evidence.school_dir('aa', root)
    folder.mkdir(parents=True)
    evidence.shared_dir(root).mkdir(parents=True)
    layer = 'excluded-unresolved-audit.json'
    original = dict(school='aa', reviewer='old-reviewer',
        verdicts=[dict(name=f'Original {i}', verdict='pass', evidence='Prior literal source') for i in range(50)])
    (folder / layer).write_text(json.dumps(original))
    evidence.import_all(['aa'], dest=stores, root=root, log=lambda *_: None)
    store_path = evidence.store_path
    path = store_path('aa', stores)
    with sqlite3.connect(path) as connection:
        # Reproduce historical tied slots in this disposable fixture only.
        connection.execute('UPDATE evidence SET seq=0')
    monkeypatch.setattr(evidence, 'store_path', lambda key, stores_dir=None: store_path(key, stores_dir or stores))
    monkeypatch.setattr(evidence, 'source_of', lambda _: 'store')
    monkeypatch.setattr(delivery, 'KEY', 'aa')
    monkeypatch.setenv('ATLAS_SESSION', 'source-worker')
    rows = evidence.find('aa', layer)
    assert len(rows) == 50 and {row[2] for row in rows} == {0}
    assert json.loads(evidence.rendered('aa')[layer]) == original
    replacement = dict(school='aa', reviewer='independent-reviewer',
        verdicts=[dict(name=f'Current {i}', verdict='pass', evidence='Current reviewed source') for i in range(50)])
    delivery.excluded_slots(rows, original, replacement)
    invalid_rows = [[], rows[:-1], [rows[0], rows[0], *rows[2:]]]
    for coordinate, value in [(1, 1), (3, 'unexpected-map-key')]:
        changed = [list(row) for row in rows]
        changed[0][coordinate] = value
        invalid_rows.append(changed)
    for invalid in invalid_rows:
        with pytest.raises(AssertionError):
            delivery.excluded_slots(invalid, original, replacement)
    with pytest.raises(AssertionError, match='rendered verdict order'):
        delivery.excluded_slots(list(reversed(rows)), original, replacement)
    delivery.transfer_excluded(replacement, rows, 'independent-review.json', lambda *a, **kw: None)
    actual = evidence.find('aa', layer)
    assert [row[:5] for row in actual] == [row[:5] for row in rows]
    assert json.loads(evidence.rendered('aa')[layer]) == replacement
    with sqlite3.connect(path) as connection:
        history = connection.execute('SELECT evidence_id, old_record FROM write_log ORDER BY id').fetchall()
    assert history == [(row[0], evidence.compact(row[5])) for row in rows]


def test_install_materializes_after_reviewed_sync_without_changing_scientific_provenance(delivery, tmp_path):
    source, destination = tmp_path / 'source.json', tmp_path / 'destination.json'
    source.write_text('{"builtAt":"2020-01-01","producer":"original-scientific-build"}')
    destination.write_text('previous canonical bytes')
    row = dict(name='pis.json', source=str(source), destination=str(destination),
               before=delivery.C.fingerprint(destination), after=delivery.C.fingerprint(source))
    out = tmp_path / 'receipt'
    out.mkdir()
    suffix = '.staged'
    delivery.stage_rows([row], out, suffix)
    temporary = destination.with_name(destination.name + suffix)
    os.utime(temporary, (1, 1))  # the preserved old pre-SCI materialization, fixture only
    reviewed = tmp_path / 'cs-related-review.json'
    reviewed.write_text('actual regenerated reviewed input')
    stamp = delivery.materialize_for_install(row, suffix)
    assert stamp >= reviewed.stat().st_mtime_ns
    assert temporary.read_bytes() == source.read_bytes()
    assert destination.read_text() == 'previous canonical bytes'
    source.write_text('changed source after staging')
    with pytest.raises(AssertionError, match='Source changed before install'):
        delivery.materialize_for_install(row, suffix)
    assert temporary.read_text().startswith('{"builtAt":"2020-01-01"')


def test_audit_rejects_changed_population_even_when_every_sample_passed(delivery):
    doc = passed_audit()
    delivery.audit_document('excluded', doc, dict(doc['population']))
    changed = dict(doc['population'], **{'PI A': 'new-fingerprint'})
    with pytest.raises(AssertionError, match='Stale audit population'):
        delivery.audit_document('excluded', doc, changed)


def test_exclusion_reviewer_must_be_independent_of_every_prior_author(delivery):
    doc = passed_audit()
    doc['workers'].append(doc['reviewer'])
    with pytest.raises(AssertionError):
        delivery.audit_document('excluded', doc, doc['population'])


def test_output_batch_checks_all_sources_before_staging_any_file(delivery, tmp_path):
    out = tmp_path / 'delivery'
    out.mkdir()
    rows = []
    for name in ('first', 'second'):
        src, dst = tmp_path / (name + '-source'), tmp_path / (name + '-canonical')
        src.write_text('new-' + name)
        dst.write_text('old-' + name)
        rows.append(dict(name=name, source=str(src), destination=str(dst),
                         before=delivery.C.fingerprint(dst), after=delivery.C.fingerprint(src)))
    Path(rows[1]['source']).write_text('changed-after-review')
    with pytest.raises(AssertionError, match='Source changed'):
        delivery.stage_rows(rows, out, '.pending')
    assert not (out / 'before').exists()
    for row in rows:
        assert Path(row['destination']).read_text() == 'old-' + row['name']
        assert not Path(row['destination'] + '.pending').exists()


def test_manifest_aliases_cannot_install_conflicting_outputs(delivery, tmp_path):
    destination = str(tmp_path / 'canonical')
    rows = [dict(name='one', destination=destination, source='source-one', before=None, after='one'),
            dict(name='two', destination=destination, source='source-two', before=None, after='two')]
    with pytest.raises(AssertionError):
        delivery.unique_rows(rows)


def test_canonical_readback_accepts_stock_findings_tuple(delivery, monkeypatch):
    monkeypatch.setattr(delivery.G, 'evaluate', lambda *args: dict(gate='pass', items=[], waived_items=[]))
    monkeypatch.setattr(delivery.SA, 'findings', lambda key, cls: ([], {'rows': 50}))
    result = delivery.canonical_readback()
    assert set(result['gates']) == set(map(str, range(6)))
    assert result['audit_counts']['identity'] == {'rows': 50}


def test_released_school_gate_pass_cannot_hide_stale_identity_audit(delivery, monkeypatch):
    monkeypatch.setattr(delivery.G, 'evaluate', lambda *args: dict(gate='pass', items=[], waived_items=[]))
    monkeypatch.setattr(delivery.SA, 'findings', lambda key, cls:
                        (['identity audit stale'], {'rows': 50}) if cls == 'identity' else ([], {'rows': 50}))
    with pytest.raises(AssertionError, match='identity audit stale'):
        delivery.canonical_readback()


@pytest.mark.parametrize(('verdict', 'message'), [
    ('pending', 'Final independent review is not accepted'),
    ('pass', 'Canonical promotion is not approved'),
])
def test_pending_approval_cannot_reach_the_evidence_store(delivery, monkeypatch, tmp_path, verdict, message):
    monkeypatch.delenv('CS_ATLAS_EVIDENCE_DIR', raising=False)
    monkeypatch.setattr(delivery.P, 'overlay_main', lambda: None)
    monkeypatch.setattr(delivery.E, '__file__', str(delivery.SOURCE / 'tools/evidence_store.py'))
    def unexpected_store_access(*args, **kwargs):
        raise AssertionError('Evidence store was reached before final approval')
    monkeypatch.setattr(delivery.E, 'store_path', unexpected_store_access)
    path = tmp_path / 'review.json'
    path.write_text(json.dumps(dict(school='michigan', verdict=verdict,
                                   canonical_promotion_approved=False,
                                   all_valid_prior_facts_preserved=False)))
    with pytest.raises(AssertionError, match=message):
        delivery.preflight(tmp_path / 'candidate', path, delivery.sha(path), delivery.SOURCE)


def test_handoff_cannot_export_through_the_former_writers_branch(delivery, monkeypatch, tmp_path):
    monkeypatch.setenv('ATLAS_SESSION', 'new-writer')
    claim = dict(id='MICHIGAN-STAGE5-CLOSE-1209', session='new-writer', branch='agent/new-writer')
    monkeypatch.setattr(delivery.Q, 'load', lambda: [claim])
    monkeypatch.setattr(delivery.Q, 'live', lambda _: True)
    monkeypatch.setattr(delivery.subprocess, 'check_output', lambda *a, **k: 'agent/former-writer\n')
    with pytest.raises(AssertionError, match='claimed Michigan branch'):
        delivery.claimed_export(tmp_path)


def test_expired_or_foreign_writer_cannot_begin_delivery(delivery, monkeypatch, tmp_path):
    monkeypatch.setenv('ATLAS_SESSION', 'new-writer')
    claim = dict(id='MICHIGAN-STAGE5-CLOSE-1209', session='other-writer', branch='agent/other')
    monkeypatch.setattr(delivery.Q, 'load', lambda: [claim])
    monkeypatch.setattr(delivery.Q, 'live', lambda _: True)
    with pytest.raises(AssertionError, match='Another session owns'):
        delivery.claimed_export(tmp_path)


def test_unsigned_scientific_core_change_cannot_begin_delivery(delivery, tmp_path):
    path = tmp_path / 'tools/pihier/papers.py'
    path.parent.mkdir(parents=True)
    path.write_text('changed scientific core')
    with pytest.raises(AssertionError, match='lack exact independent approval'):
        delivery.delivery_runtime({'tools/pihier/papers.py': 'old'}, 'producer', {}, tmp_path, tmp_path)


def test_runtime_approval_must_match_the_exact_changed_bytes(delivery, tmp_path):
    path = tmp_path / 'tools/listing_formats.py'
    path.parent.mkdir(parents=True)
    path.write_text('new formatter')
    approval = tmp_path / 'runtime-review.json'
    approval.write_text(json.dumps(dict(verdict='pass', reviewer='independent',
        native_producer_commit='producer', approved_runtime_differences={})))
    review = dict(reviewer='independent', receipts={'delivery_runtime': delivery.ref(approval)})
    with pytest.raises(AssertionError, match='another exact delta'):
        delivery.delivery_runtime({'tools/listing_formats.py': 'old'}, 'producer', review, tmp_path, tmp_path)


@pytest.mark.parametrize('field,value', [('reviewer', 'source-worker'), ('native_producer_commit', 'other-producer')])
def test_runtime_review_cannot_be_reused_for_another_signer_or_producer(delivery, tmp_path, field, value):
    path = tmp_path / 'tools/stage_gate.py'
    path.parent.mkdir(parents=True)
    path.write_text('current gates')
    expected = {'tools/stage_gate.py': 'old'}
    approved = dict(verdict='pass', reviewer='independent', native_producer_commit='producer',
        approved_runtime_differences={'tools/stage_gate.py': dict(before='old', after=delivery.sha(path))})
    approved[field] = value
    approval = tmp_path / 'runtime-review.json'
    approval.write_text(json.dumps(approved))
    review = dict(reviewer='independent', receipts={'delivery_runtime': delivery.ref(approval)})
    with pytest.raises(AssertionError):
        delivery.delivery_runtime(expected, 'producer', review, tmp_path, tmp_path)
