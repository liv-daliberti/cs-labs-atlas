"""Apply the frozen CMU pool only after exact and fresh-sample approval.

Uses the authoritative evidence API; backups and an operation journal permit
inspection after interruption. Native outputs are never written here.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import evidence_store as E

AUTHOR = 'codex-epfl-stage06-20261219'
LAYER = 'labpage-additions.json'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    temporary = path.with_suffix('.part')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def backup(directory):
    path, checksum, nbytes = E.backup_one('cmu', directory)
    return dict(path=str(path), sha256=checksum, bytes=nbytes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('proposal', 'approval', 'sample-review', 'preview', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    assert args.out.resolve().is_relative_to(P.SCRATCH.resolve())
    checkpoint = args.out.with_suffix('.checkpoint.json')
    assert not args.out.exists() and not checkpoint.exists(), 'Inspect any prior application before resuming'
    proposal, approval, sample, preview = map(read, (args.proposal, args.approval, args.sample_review, args.preview))
    proposal_sha = sha(args.proposal)
    assert approval['proposal_sha256'] == sample['proposal_sha256'] == preview['proposal_sha256'] == proposal_sha
    assert approval['reviewer'] != AUTHOR and approval['decision'] == 'approve_exact_pool_repair'
    assert set(approval['approved_case_ids']) == {case['id'] for case in proposal['cases']}
    assert set(approval['approved_retention_indices']) == {77, 78}
    assert sample['accepted'] and sample['membership_errors'] + .5 * sample['doubtful_count'] <= 1.5
    assert sample['role_or_year_errors'] <= 3
    assert not preview['issues'] and len(preview['retained_proposal_checks']) == len(proposal['new_students'])
    directory = args.proposal.parent
    draw_path = directory / 'round10-original-draw.json'
    draw = read(draw_path)
    assert sample['draw_sha256'] == sha(draw_path)
    assert draw['proposal_sha256'] == proposal_sha and draw['sampled'] == 30 and draw['round'] == 10
    assert draw['student_population_sha256'] == digest(proposal['new_students'])
    assert len(draw['sample_indices']) == len(set(draw['sample_indices'])) == 30
    assert [item['row'] for item in draw['sample']] == [proposal['new_students'][i] for i in draw['sample_indices']]
    for receipt in proposal['source_fact_receipts']:
        assert sha(Path(receipt['path'])) == receipt['sha256']
    rendered = E.rendered('cmu')
    before = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in rendered.items()}
    assert before[LAYER] == proposal['guards']['additions_sha256']
    assert before['few-students-evidence.json'] == proposal['guards']['authoritative_few_export_sha256']
    native = P.data('students.json', 'cmu')
    assert sha(native) == proposal['guards']['native_students_sha256']
    old_additions = json.loads(rendered[LAYER])
    assert digest(old_additions['papers']) == proposal['guards']['papers_sha256']
    rows = {row[2]: row for row in E.find('cmu', LAYER) if row[1] == 0}
    assert len(rows) == len(proposal['cases']) == 276
    for case in proposal['cases']:
        assert rows[case['proposal_index']][5] == case['before']
        assert digest(case['before']) == case['before_sha256']
    few_rows = E.find('cmu', 'few-students-evidence.json')
    for operation in proposal['qualified_native_retention_operations']:
        found = [row for row in few_rows if row[5]['pi'] == operation['after']['pi']]
        assert (found[0][5] if found else None) == operation['before']
    acceptance_rows = E.find('cmu', 'labpage-acceptance.json')
    assert len(acceptance_rows) == 1
    old_acceptance = copy.deepcopy(acceptance_rows[0][5])
    assert old_acceptance['papers']['accepted'] and old_acceptance['students'].get('round_limit_extended_by_owner') == 10
    old_rounds = json.loads(rendered['labpage-handcheck.json'])['rounds']
    assert [row['round'] for row in old_rounds] == list(range(1, 9))
    r9_review_path = directory / 'independent-student-pool-round9-fresh30-review.v1.json'
    r9_exact_path = directory / 'independent-student-pool-exact-review.v1.json'
    r9_draw_path = directory / 'round9-original-draw.json'
    r9_review, r9_draw = read(r9_review_path), read(r9_draw_path)
    assert read(r9_exact_path)['decision'] == 'reject_exact_pool_repair'
    backup_dir = args.out.parent / 'student-pool-store-backups'
    first_backup = backup(backup_dir / 'before')
    journal = dict(school='cmu', proposal_sha256=proposal_sha,
                   approval_sha256=sha(args.approval), fresh_sample_review_sha256=sha(args.sample_review),
                   before_managed_sha256=before, backup_before=first_backup, operations=[])
    save(checkpoint, journal)

    def record_operation(layer, rec, **kwargs):
        eid = E.record('cmu', layer, rec, source=str(args.approval), decided_by=AUTHOR,
                       reviewed_by=approval['reviewer'], **kwargs)
        journal['operations'].append(dict(layer=layer, evidence_id=eid, operation='record'))
        save(checkpoint, journal)
        return eid

    for case in proposal['cases']:
        eid = rows[case['proposal_index']][0]
        if case['after'] is not None:
            record_operation(LAYER, case['after'], supersede=eid,
                             note='Exact source-qualified V2; full preimage retained in write_log: ' + case['id'])
        else:
            old = E.retract('cmu', LAYER, eid, source=str(args.approval), decided_by=AUTHOR,
                            reviewed_by=approval['reviewer'],
                            note=case['source_disposition'] + '; positive original preserved in retract_log and frozen proposal. No absence or global identity exclusion.')
            assert old == case['before']
            journal['operations'].append(dict(layer=LAYER, evidence_id=eid, operation='retract', case_id=case['id']))
            save(checkpoint, journal)
    for operation in proposal['qualified_native_retention_operations']:
        found = [row for row in few_rows if row[5]['pi'] == operation['after']['pi']]
        record_operation('few-students-evidence.json', operation['after'], supersede=found[0][0] if found else None,
                         note='Preserve positive undated generic membership; no inherited destination PhD role or capture-year date.')
    new_rendered = E.rendered('cmu')
    new_sha = hashlib.sha256(new_rendered[LAYER].encode()).hexdigest()
    assert new_sha == proposal['expected_additions_export']['sha256'] == draw['expected_additions_sha256']
    assert digest(json.loads(new_rendered[LAYER])['papers']) == proposal['guards']['papers_sha256']
    for number, original_draw, review, review_path in ((9, r9_draw, r9_review, r9_review_path),
                                                      (10, draw, sample, args.sample_review)):
        stats = dict(sampled=30, sample_size=30, seed=original_draw['seed'])
        if number == 9:
            stats.update(membership_errors=0, doubtful_count=0, role_or_year_errors=3)
        else:
            stats.update({key: review[key] for key in ('membership_errors', 'doubtful_count', 'role_or_year_errors')})
        rnd = dict(round=number, date=approval['reviewed_on'][:10],
                   label='Independent source-qualified pool review; frozen original draw retained',
                   additions_generated_at=old_additions['generated_at'],
                   additions_sha256=original_draw['expected_additions_sha256'],
                   students=stats, papers=None, items={},
                   membership_score=stats['membership_errors'] + .5 * stats['doubtful_count'],
                   role_year_errors=stats['role_or_year_errors'], paper_score=None,
                   result='exact_batch_rejected_before_application' if number == 9 else 'pass',
                   numeric_bar_pass=True, exact_batch_accepted=number == 10,
                   independent_review=dict(path=str(review_path.resolve()), sha256=sha(review_path)))
        if number == 9:
            rnd['note'] = 'Numeric bar passed (0 membership,0 doubtful,3 role/year); exact V1 rejected for known source/encoding issues before science application. Round remains spent and cannot authorize V2.'
        record_operation('labpage-handcheck.json', rnd)
    acceptance = copy.deepcopy(old_acceptance)
    acceptance.update(decided_at=approval['reviewed_on'][:10], additions_sha256=new_sha)
    acceptance['students'] = dict(accepted=True, round=10, sample_size=30, sampled=30, seed=draw['seed'],
                                  round_limit_extended_by_owner=10,
                                  membership_errors=sample['membership_errors'], doubtful_count=sample['doubtful_count'],
                                  role_or_year_errors=sample['role_or_year_errors'],
                                  counts=dict(proposed=len(proposal['new_students'])),
                                  exact_approval_sha256=sha(args.approval), independent_review_sha256=sha(args.sample_review),
                                  reason='Complete276 source-class repair; exact V2 approved and new independent round10 passes. All prior rounds and positive holds retained; no waiver.')
    assert acceptance['papers'] == old_acceptance['papers']
    record_operation('labpage-acceptance.json', acceptance, supersede=acceptance_rows[0][0],
                     note='Accept only corrected student pool on fresh round10. Restamp enclosing export hash;213 paper rows and accepted paper decision unchanged.')
    after_rendered = E.rendered('cmu')
    allowed = {LAYER, 'few-students-evidence.json', 'labpage-handcheck.json', 'labpage-acceptance.json'}
    assert all(hashlib.sha256(text.encode()).hexdigest() == before[name]
               for name, text in after_rendered.items() if name not in allowed)
    assert json.loads(after_rendered['labpage-handcheck.json'])['rounds'][:8] == old_rounds
    journal['exported_files'] = E.sync('cmu', root=Path.cwd())
    assert sha(native) == proposal['guards']['native_students_sha256']
    journal.update(backup_after=backup(backup_dir / 'after'),
                   counts=proposal['counts'], protected_prior_rounds=8, preserved_rejected_round=9,
                   accepted_round=10, native_written=False, native_rebuilds=0,
                   protected_papers_unchanged=True, unrelated_managed_layers_unchanged=True,
                   additions_sha256=new_sha)
    save(args.out, journal)
    print(json.dumps(dict(accepted_round=10, retained=len(proposal['new_students']),
                          held=len(proposal['held_original_proposals']), operations=len(journal['operations']))))


if __name__ == '__main__':
    main()
