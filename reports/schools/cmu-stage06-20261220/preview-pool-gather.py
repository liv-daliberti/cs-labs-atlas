"""Read-only functional projection of the frozen pool through the real gather."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import atlas_paths as P
from pihier import census, students as S
from pihier.common import Ctx
from pihier.names import Name
from pihier.links import student_role_ok


def digest(row):
    return hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proposal', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert args.out.resolve().is_relative_to(P.SCRATCH.resolve()) and not args.out.exists()
    proposal = json.loads(args.proposal.read_text())
    baseline_path = P.data('students.json', 'cmu')
    assert hashlib.sha256(baseline_path.read_bytes()).hexdigest() == proposal['guards']['native_students_sha256']
    assert hashlib.sha256(P.data('labpage-additions.json', 'cmu').read_bytes()).hexdigest() == proposal['guards']['additions_sha256']
    baseline = json.loads(baseline_path.read_text())
    ctx = Ctx('cmu', out=baseline_path.parent)
    for step in [census.load, census.reviewed_inputs, census.pi_records, census.index_pis]:
        step(ctx)
    original = S.accepted_additions
    original_read = S.read

    def projected(school, kind, here=None, n=None):
        if school == 'cmu' and kind == 'students':
            return copy.deepcopy(proposal['new_students'])
        return original(school, kind, here, n)

    def projected_read(path):
        value = original_read(path)
        if path.name == 'few-students-evidence.json':
            assert hashlib.sha256(path.read_bytes()).hexdigest() == proposal['guards']['authoritative_few_export_sha256']
            for operation in proposal['qualified_native_retention_operations']:
                if operation['before'] is None:
                    value.append(copy.deepcopy(operation['after']))
                else:
                    assert sum(row == operation['before'] for row in value) == 1
                    value = [copy.deepcopy(operation['after']) if row == operation['before'] else row for row in value]
        return value

    with patch.object(S, 'accepted_additions', projected), patch.object(S, 'read', projected_read), \
            patch('requests.sessions.Session.send', side_effect=RuntimeError('Offline source projection')):
        S.gather(ctx)
    affected = {(r['pi'], m['person']) for r in proposal['native_overlaps'] for m in r['before_members']}
    checks, issues = [], []
    retention_checks = []
    for operation in proposal['qualified_native_retention_operations']:
        student = operation['student']
        hits = [r for r in ctx.stu.get(operation['after']['pi'], {}).values() if r['name'] == student['name']]
        valid = len(hits) == 1 and hits[0]['roles'] == ['member'] and not student_role_ok(hits[0])
        if not valid:
            issues.append(dict(proposal_index=operation['proposal_index'], issue='qualified association retention differs', actual=hits))
        retention_checks.append(dict(proposal_index=operation['proposal_index'], valid=valid, actual=hits))
    for case in proposal['cases']:
        after = case['after']
        if after is None:
            continue
        rows = ctx.stu.get(after['pi'], {})
        hits = [r for r in rows.values() if Name([after['name']]).match(r['name'])]
        expected = dict(type='researched_membership', years=[y for y in after['years'] or [] if y is not None],
                        role=after['role'], sources=S.researched_sources(after),
                        **({'auto': True} if after.get('auto') else {}))
        valid = [r for r in hits if expected in r['relations']]
        if len(valid) != 1:
            issues.append(dict(proposal_index=case['proposal_index'], issue='expected reviewed relation not retained exactly once',
                               expected=expected, actual=hits))
        else:
            checks.append(dict(proposal_index=case['proposal_index'], pi=after['pi'], member=valid[0],
                               postimage_sha256=digest(valid[0])))
    outside_changes = []
    for pi, rows in baseline.items():
        for member in rows:
            if (pi, member['person']) in affected:
                continue
            current = ctx.stu.get(pi, {}).get(member['person'])
            if current != member:
                outside_changes.append(dict(pi=pi, person=member['person'], before=member, current_gather=current))
    report = dict(school='cmu', method='Real census and students.gather with a read-only virtual accepted student-pool input; stop before native writes. This simulates inputs, not an audit acceptance.',
                  proposal_sha256=hashlib.sha256(args.proposal.read_bytes()).hexdigest(),
                  scientific_inputs_changed=False, native_written=False, acceptance_granted=False,
                  projected_members=sum(map(len, ctx.stu.values())), retained_proposal_checks=checks,
                  qualified_native_retention_checks=retention_checks,
                  baseline_members=sum(map(len, baseline.values())), native_overlap_members=len(affected),
                  native_overlap_postimages=[dict(pi=pi, person=person, member=ctx.stu.get(pi, {}).get(person))
                                            for pi, person in sorted(affected)],
                  outside_targets_different_at_gather=outside_changes,
                  qualification='Gather precedes paper corroboration, weak-role drops and later scientific reviews. Final conservation is rechecked after the one complete native build.',
                  issues=issues)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(retained_checked=len(checks), issues=len(issues),
                          outside_gather_differences=len(outside_changes))))
    assert not issues, 'Inspect preserved exact projection findings before approval'


if __name__ == '__main__':
    main()
