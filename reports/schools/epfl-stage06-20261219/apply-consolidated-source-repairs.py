"""Restartably apply only one wholly approved exact consolidated proposal."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
import evidence_store as E
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(E.compact(value).encode()).hexdigest()


def save(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--proposal', required=True)
    parser.add_argument('--review', required=True)
    parser.add_argument('--receipt-stem', required=True)
    args = parser.parse_args()
    root = Path(os.environ['EPFL_REPAIR_EXPORT_ROOT']).resolve()
    report = Path(os.environ['EPFL_REPAIR_REPORT_ROOT']).resolve()
    assert root == Path(os.environ['SNAPSHOT_REPO']).resolve()
    assert not os.environ.get('CS_ATLAS_EVIDENCE_DIR'), 'Scientific decisions must use the authoritative school store, never the private audit-store override'
    proposal_path, review_path = report / args.proposal, report / args.review
    assert proposal_path.resolve().parent == report and review_path.resolve().parent == report
    assert Path(args.receipt_stem).name == args.receipt_stem
    checkpoint_path = BASE / (args.receipt_stem + '-checkpoint.json')
    receipt_path = BASE / (args.receipt_stem + '-receipt.json')
    proposal, review = json.loads(proposal_path.read_text()), json.loads(review_path.read_text())
    assert E.store_path('epfl').resolve() == Path(proposal['authoritative_evidence_store']).resolve()
    proposal_sha, review_sha = sha(proposal_path), sha(review_path)
    persistent_review = root / 'reports/schools/epfl-stage06-20261219' / review_path.name
    assert sha(persistent_review) == review_sha
    assert review['decision'] == 'approve_exact_consolidated_scientific_repairs'
    assert review['proposal_sha256'] == proposal_sha
    assert review['reviewer'] != proposal['author']
    assert not review['held_case_ids'] and not review.get('rejected_case_ids', [])
    assert len(review['approved_case_ids']) == len(set(review['approved_case_ids'])) == len(proposal['all_case_ids'])
    assert set(review['approved_case_ids']) == set(proposal['all_case_ids'])
    fresh_binding = review['fresh20_review_binding']
    fresh_path = report / Path(fresh_binding.get('file') or fresh_binding['path']).name
    assert sha(fresh_path) == fresh_binding['sha256']
    fresh = json.loads(fresh_path.read_text())
    assert fresh['proposal']['sha256'] == proposal_sha and fresh['reviewer'] != proposal['author']
    sample_cases = proposal['new_membership_cases'] or proposal['correction_cases'] + proposal['identity_cases']
    sample_size = min(20, len(sample_cases))
    assert sample_size > 0
    assert fresh['sample_result'] == 'pass' and fresh['sample_size'] == sample_size
    assert len(fresh['case_verdicts']) == sample_size and all(c['verdict'] == 'pass' for c in fresh['case_verdicts'])
    assert fresh['protocol_bars'] == dict(membership_errors_max=1, role_year_errors_max=2, doubtful_weight=0.5)
    assert len(fresh['sample_case_ids']) == len(set(fresh['sample_case_ids'])) == sample_size
    assert set(fresh['sample_case_ids']).issubset(c['case_id'] for c in sample_cases)
    draw_path = Path(fresh['draw_binding']['path'])
    assert sha(draw_path) == fresh['draw_binding']['sha256']
    draw = json.loads(draw_path.read_text())
    assert draw['proposal']['sha256'] == proposal_sha
    assert draw['sample_size'] == sample_size and fresh['sample_case_ids'] == draw['sample_case_ids']
    replay_binding = review['full_gather_replay_binding']
    replay_path = report / Path(replay_binding.get('file') or replay_binding['path']).name
    assert sha(replay_path) == replay_binding['sha256']
    replay = json.loads(replay_path.read_text())
    assert replay['proposal']['sha256'] == proposal_sha and not replay['issues']
    assert replay['all_exact_postimages_verified'] and replay['all_new_memberships_verified']
    independent_binding = review['independent_full_gather_replay_binding']
    independent_path = Path(independent_binding['path'])
    assert sha(independent_path) == independent_binding['sha256']
    independent = json.loads(independent_path.read_text())
    assert independent['reviewer'] != proposal['author']
    assert independent['proposal']['sha256'] == proposal_sha and not independent['issues']
    assert independent['exact_new_relation_role_year_source_assertions'] is True
    assert independent['all_exact_postimages_verified'] and independent['all_new_memberships_verified']
    assert independent['counts'] == replay['counts']
    for binding in proposal['proposal_parts']:
        assert sha(report / binding['file']) == binding['sha256']
    for binding in proposal['independent_source_facts_and_errata']:
        assert sha(report / binding['file']) == binding['sha256']
    for key in ['required_independent_rejection', 'previous_rejected_proposal']:
        if key in proposal:
            binding = proposal[key]
            assert sha(report / binding['file']) == binding['sha256']
    expected = []
    metadata = dict(proposal_sha256=proposal_sha, independent_review_sha256=review_sha,
                    reviewed_by=review['reviewer'], reviewed_on=review['reviewed_on'])
    for case in proposal['identity_cases']:
        record = copy.deepcopy(case['identity_decision'])
        record.update(metadata, case_id=case['case_id'])
        expected.append(dict(layer='student-identity-review.json', shared=True, record=record,
                             case_ids=[case['case_id']], supersede=None, old_record=None))
    for case in proposal['correction_cases']:
        record = copy.deepcopy(case['correction'])
        record.update(metadata, case_id=case['case_id'])
        expected.append(dict(layer='student-corrections.json', shared=True, record=record,
                             case_ids=[case['case_id']], supersede=case['supersedes_evidence_id'],
                             old_record=case['supersedes_existing_correction']))
    for operation in proposal['few_students_store_operations']:
        record = copy.deepcopy(operation['record'])
        record.update(metadata, source_repair_case_ids=operation['case_ids'])
        expected.append(dict(layer='few-students-evidence.json', shared=False, record=record,
                             case_ids=operation['case_ids'], supersede=operation['supersedes_evidence_id'],
                             old_record=operation['before_record']))
    for layer in {r['layer'] for r in expected}:
        schema = json.loads((root / 'schemas' / (layer.removesuffix('.json') + '.schema.json')).read_text())
        assert not validate([r['record'] for r in expected if r['layer'] == layer], schema)
    shared_paths = {layer: E.shared_dir(root) / layer for layer in ['student-identity-review.json', 'student-corrections.json']}
    if checkpoint_path.exists():
        checkpoint = json.loads(checkpoint_path.read_text())
        assert checkpoint['proposal_sha256'] == proposal_sha and checkpoint['independent_review_sha256'] == review_sha
    else:
        # Every scientific input remains the exact frozen preimage before the
        # first API write. Root exports and private build overlay are distinct.
        for binding in proposal['input_bindings'].values():
            assert sha(Path(binding['path'])) == binding['sha256']
        assert not E.check_view('epfl', root=root)
        assert sha(E.school_dir('epfl', root) / 'few-students-evidence.json') == proposal['input_bindings']['few_students']['sha256']
        for layer, binding_key in [('student-identity-review.json', 'shared_identities'), ('student-corrections.json', 'shared_corrections')]:
            frozen = json.loads(Path(proposal['input_bindings'][binding_key]['path']).read_text())
            current = json.loads(shared_paths[layer].read_text())
            assert [r for r in frozen if r.get('school') == 'epfl'] == [r for r in current if r.get('school') == 'epfl']
        other_rows = {layer: [r for r in json.loads(path.read_text()) if r.get('school') != 'epfl'] for layer, path in shared_paths.items()}
        checkpoint = dict(school='epfl', proposal_sha256=proposal_sha, independent_review_sha256=review_sha,
                          before_store_backup_sha256=E.backup(['epfl'])['epfl'],
                          other_school_shared_rows=other_rows, records=[])
        save(checkpoint_path, checkpoint)
    for layer, path in shared_paths.items():
        assert [r for r in json.loads(path.read_text()) if r.get('school') != 'epfl'] == checkpoint['other_school_shared_rows'][layer]
    # A crash after an API commit but before checkpoint update is safe: the
    # active record is recognized by its complete exact serialized postimage.
    active = {layer: {r[0]: r[-1] for r in E.find('epfl', layer)} for layer in {r['layer'] for r in expected}}
    applied = []
    for index, operation in enumerate(expected):
        layer, record, supersede = operation['layer'], operation['record'], operation['supersede']
        same = [eid for eid, old in active[layer].items() if old == record]
        assert len(same) <= 1
        if same:
            eid = same[0]
            assert supersede is None or eid == supersede
        else:
            if supersede is not None:
                assert active[layer][supersede] == operation['old_record'], (layer, supersede)
            eid = E.record('epfl', layer, record, source=str(persistent_review),
                           decided_by=proposal['author'], reviewed_by=review['reviewer'],
                           supersede=supersede, shared=operation['shared'],
                           note='Exact consolidated source-repair postimage independently approved; all other histories/source holds preserved. Coupled identities and guards recorded in this same batch before any export or native rebuild.')
            active[layer][eid] = record
        applied.append(dict(layer=layer, evidence_id=eid, case_ids=operation['case_ids'], action='supersede' if supersede is not None else 'add', record_sha256=digest(record)))
        checkpoint['records'] = applied
        save(checkpoint_path, checkpoint)
        if (index + 1) % 25 == 0:
            print(json.dumps(dict(recorded=index + 1, total=len(expected))), flush=True)
    school_exports = E.sync('epfl', root=root)
    shared_exports = E.sync_shared('epfl', root=root)
    assert set(school_exports).issubset({'few-students-evidence.json'})
    assert set(shared_exports).issubset(set(shared_paths))
    for layer, path in shared_paths.items():
        assert [r for r in json.loads(path.read_text()) if r.get('school') != 'epfl'] == checkpoint['other_school_shared_rows'][layer]
    for operation in expected:
        matches = [r for r in E.find('epfl', operation['layer']) if r[-1] == operation['record']]
        assert len(matches) == 1
    assert not E.check_view('epfl', root=root)
    checkpoint.update(records=applied, school_exports=school_exports, shared_exports=shared_exports,
                      after_store_backup_sha256=E.backup(['epfl'])['epfl'],
                      other_school_rows_unchanged=True, native_rebuilt_or_promoted=False,
                      exported_sha256={name: sha(E.shared_dir(root) / name) for name in shared_paths},
                      few_students_sha256=sha(E.school_dir('epfl', root) / 'few-students-evidence.json'),
                      expected_native_members=replay['counts']['post_correction_members'],
                      scientific_store_operations=len(applied))
    # The large before-state shared slices remain in the private checkpoint;
    # the public receipt binds them by hash without repeating other schools.
    receipt = {k: v for k, v in checkpoint.items() if k != 'other_school_shared_rows'}
    receipt['other_school_shared_rows_sha256'] = {layer: digest(rows) for layer, rows in checkpoint['other_school_shared_rows'].items()}
    save(receipt_path, receipt)
    print(json.dumps(dict(receipt=str(receipt_path), recorded=len(applied), expected_native_members=receipt['expected_native_members'])), flush=True)


if __name__ == '__main__':
    main()
