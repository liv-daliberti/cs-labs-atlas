"""Verify completed scientific writes after the linked-view export assertion.

This recovery never records or replays a scientific decision. It is limited to
the observed linked private export, checks the complete original operation
journal and unaffected layers, and completes the missing after-backup/receipt.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

import atlas_paths as P
import evidence_store as E


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('proposal', 'approval', 'preview', 'checkpoint', 'checkout', 'candidate', 'baseline-seal', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    assert not os.environ.get('CS_ATLAS_EVIDENCE_DIR')
    assert not args.out.exists() and args.out.resolve().is_relative_to(P.SCRATCH.resolve())
    proposal, approval, preview, journal = map(read, (args.proposal, args.approval, args.preview, args.checkpoint))
    assert approval['decision'] == 'approve_exact_source_local_student_repairs'
    assert not proposal['pending'] and not preview['unrelated_changes']
    assert all(c['exact_postimage'] for c in preview['correction_checks'])
    assert journal['proposal_sha256'] == approval['proposal_sha256'] == preview['proposal_sha256'] == sha(args.proposal)
    assert journal['approval_sha256'] == sha(args.approval)
    assert journal['preview_sha256'] == approval['preview_sha256'] == sha(args.preview)
    for receipt in proposal['bindings']:
        assert sha(Path(receipt['path'])) == receipt['sha256']
    decisions = [case['after_decision'] for case in proposal['cases']]
    assert digest(decisions) == approval['approved_decisions_sha256']
    assert approval['approved_case_keys'] == [[case['pi'], case['person']] for case in proposal['cases']]
    assert len(journal['operations']) == len(decisions)
    branch = E.shared_dir(args.checkout) / 'student-corrections.json'
    private = E.shared_dir(args.candidate) / 'student-corrections.json'
    assert private.is_symlink() and private.resolve() == branch.resolve(), 'Recovery only covers the observed linked export'
    original = subprocess.check_output(['git', '-C', str(args.checkout), 'show',
                                        'HEAD:' + str(branch.relative_to(args.checkout))])
    assert hashlib.sha256(original).hexdigest() == preview['before_corrections_sha256']
    before = json.loads(original)
    old = [row for row in before if row.get('school') == 'cmu']
    current_rows = E.find('cmu', 'student-corrections.json')
    assert [row[5] for row in current_rows] == old + decisions
    assert [row[0] for row in current_rows[:len(old)]] == journal['original_shared_evidence_ids']
    for index, (operation, row, decision) in enumerate(zip(journal['operations'], current_rows[len(old):], decisions)):
        assert operation == dict(index=index, evidence_id=row[0], pi=decision['pi'], student=decision['student'],
                                 action=decision['action'], decision_sha256=digest(decision))
    protected = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in E.rendered('cmu').items()}
    assert protected == journal['protected_managed_layer_sha256']
    baseline = read(args.baseline_seal)
    changed = []
    for name, (current, rendered) in E.shared_texts('cmu', root=args.candidate).items():
        assert current == rendered
        path = E.shared_dir(args.candidate) / name
        previous = baseline['inputs'][str(path)]['fingerprint']['sha256']
        if sha(path) != previous:
            changed.append(name)
    assert changed == ['student-corrections.json']
    assert all(current == rendered for current, rendered in E.shared_texts('cmu', root=args.checkout).values())
    for path in (branch, private):
        after = read(path)
        assert [row for row in after if row.get('school') == 'cmu'] == old + decisions
        assert [row for row in after if row.get('school') != 'cmu'] == [row for row in before if row.get('school') != 'cmu']
    assert sha(Path(journal['backup_before']['path'])) == journal['backup_before']['sha256']
    backup_dir = Path(journal['backup_before']['path']).parent.parent / 'after'
    assert not backup_dir.exists()
    name, checksum, size = E.backup_one('cmu', backup_dir)
    journal.update(backup_after=dict(path=str(name), sha256=checksum, bytes=size),
                   applied=len(decisions), appended_only=True, original_corrections_preserved=True,
                   protected_school_layers_unchanged=True, other_school_slices_unchanged=True,
                   branch_changed=['student-corrections.json'], private_changed=[],
                   private_view_linked_to_checkout=True,
                   branch_corrections_sha256=sha(branch), private_corrections_sha256=sha(private),
                   recovery_scientific_writes=0, native_outputs_written=False,
                   original_application_job='33038428', original_application_job_result='FAILED 1:0 after recording and export synchronization',
                   recovery_reason='Private reviewed view links to checkout; its bytes changed during checkout sync, so the second sync correctly returned no changed names.',
                   status='approved_batch_applied_not_native_closeout')
    args.out.write_text(json.dumps(journal, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(applied=journal['applied'], recovery_scientific_writes=0, status=journal['status'])))


if __name__ == '__main__':
    main()
