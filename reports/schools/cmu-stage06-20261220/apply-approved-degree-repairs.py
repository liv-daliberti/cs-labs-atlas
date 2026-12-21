"""Apply one independently approved CMU correction batch through the evidence API.

The private replay, all source/input bindings and every decision are checked
before the first write. The existing correction rows are preserved; new guarded
rows are appended to CMU's shared-file slice only. No native outputs are written.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
import evidence_store as E

AUTHOR = 'codex-epfl-stage06-20261219'
LAYER = 'student-corrections.json'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    part = path.with_suffix('.part')
    part.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    part.replace(path)


def backup(path):
    name, checksum, size = E.backup_one('cmu', path)
    return dict(path=str(name), sha256=checksum, bytes=size)


def managed_hashes():
    return {name: hashlib.sha256(text.encode()).hexdigest() for name, text in E.rendered('cmu').items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('proposal', 'approval', 'preview', 'checkout', 'candidate', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    assert not os.environ.get('CS_ATLAS_EVIDENCE_DIR'), 'Never apply science to a private audit clone'
    assert not E.store_path('cmu').resolve().is_relative_to(P.SCRATCH.resolve())
    assert args.out.resolve().is_relative_to(P.SCRATCH.resolve())
    checkpoint = args.out.with_suffix('.checkpoint.json')
    assert not args.out.exists() and not checkpoint.exists(), 'Inspect any previous application before resuming'
    proposal, approval, preview = map(read, (args.proposal, args.approval, args.preview))
    assert not proposal['pending'] and not preview['pending_source_judgments']
    assert approval['decision'] == 'approve_exact_source_local_student_repairs'
    assert approval['reviewer'] != AUTHOR and approval['reviewed_on']
    assert approval['proposal_sha256'] == preview['proposal_sha256'] == sha(args.proposal)
    assert approval['preview_sha256'] == sha(args.preview)
    decisions = [c['after_decision'] for c in proposal['cases']]
    assert approval['approved_decisions_sha256'] == digest(decisions)
    assert approval['approved_case_keys'] == [[c['pi'], c['person']] for c in proposal['cases']]
    assert not preview['unrelated_changes'] and all(c['exact_postimage'] for c in preview['correction_checks'])
    assert len(preview['correction_checks']) == len(decisions)
    assert all(d['school'] == 'cmu' and d['action'] in {'replace_relations', 'drop'} for d in decisions)
    for receipt in proposal['bindings']:
        assert sha(Path(receipt['path'])) == receipt['sha256'], 'Reviewed input changed: ' + receipt['path']
    shared_path = E.shared_dir(args.checkout) / LAYER
    private_path = E.shared_dir(args.candidate) / LAYER
    assert sha(private_path) == preview['before_corrections_sha256']
    branch_before, private_before = read(shared_path), read(private_path)
    old_rows = E.find('cmu', LAYER)
    old_decisions = [r[5] for r in old_rows]
    assert [d for d in branch_before if d.get('school') == 'cmu'] == old_decisions
    assert [d for d in private_before if d.get('school') == 'cmu'] == old_decisions
    assert len({(d['pi'], d['student']) for d in decisions}) == len(decisions)
    assert not [name for name, (cur, new) in E.shared_texts('cmu', root=args.checkout).items() if cur != new], 'Export existing shared decisions before applying a new batch'
    protected = managed_hashes()
    directory = args.out.parent / 'degree-episode-store-backups'
    assert not directory.exists(), 'Use a new application receipt/backup directory'
    before_backup = backup(directory / 'before')
    journal = dict(school='cmu', proposal_sha256=sha(args.proposal), approval_sha256=sha(args.approval),
                   preview_sha256=sha(args.preview), backup_before=before_backup,
                   protected_managed_layer_sha256=protected,
                   original_shared_evidence_ids=[r[0] for r in old_rows], operations=[])
    save(checkpoint, journal)
    for index, decision in enumerate(decisions):
        eid = E.record('cmu', LAYER, decision, shared=True, source=str(args.approval.resolve()),
                       decided_by=AUTHOR, reviewed_by=approval['reviewer'],
                       note='Exact independently approved source-local role/date repair; original member/source preimage is bound in the proposal. No global person exclusion or inferred absence.')
        journal['operations'].append(dict(index=index, evidence_id=eid, pi=decision['pi'], student=decision['student'],
                                          action=decision['action'], decision_sha256=digest(decision)))
        save(checkpoint, journal)
    after_rows = E.find('cmu', LAYER)
    assert [r[5] for r in after_rows] == old_decisions + decisions
    assert managed_hashes() == protected, 'A protected school layer changed'
    branch_changed = E.sync_shared('cmu', root=args.checkout)
    private_changed = E.sync_shared('cmu', root=args.candidate)
    assert branch_changed == private_changed == [LAYER], 'Only the approved correction slice may change'
    branch_after, private_after = read(shared_path), read(private_path)
    for before, after in ((branch_before, branch_after), (private_before, private_after)):
        assert [d for d in before if d.get('school') != 'cmu'] == [d for d in after if d.get('school') != 'cmu']
        assert [d for d in after if d.get('school') == 'cmu'] == old_decisions + decisions
    journal.update(backup_after=backup(directory / 'after'), applied=len(decisions),
                   appended_only=True, original_corrections_preserved=True,
                   protected_school_layers_unchanged=True, other_school_slices_unchanged=True,
                   branch_changed=branch_changed, private_changed=private_changed,
                   branch_corrections_sha256=sha(shared_path), private_corrections_sha256=sha(private_path),
                   native_outputs_written=False, status='approved_batch_applied_not_native_closeout')
    save(args.out, journal)
    print(json.dumps(dict(applied=len(decisions), status=journal['status'], receipt=str(args.out))))


if __name__ == '__main__':
    main()
