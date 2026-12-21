"""Replay proposed corrections through the real gather hook without data writes."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import atlas_paths as P
from pihier import census, links, students as S
from pihier.common import Ctx


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proposal', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert args.out.resolve().is_relative_to(P.SCRATCH.resolve()) and not args.out.exists()
    proposal = json.loads(args.proposal.read_text())
    for receipt in proposal['bindings']:
        assert hashlib.sha256(Path(receipt['path']).read_bytes()).hexdigest() == receipt['sha256']
    native_path = P.data('students.json', 'cmu')
    native = json.loads(native_path.read_text())
    correction_path = P.data('student-corrections.json')
    old_corrections = json.loads(correction_path.read_text())
    proposed_corrections = [case['after_decision'] for case in proposal['cases']]
    dry_input = args.out.with_suffix('.correction-input.json')
    assert not dry_input.exists()
    dry_input.write_text(json.dumps(old_corrections + proposed_corrections, indent=2, ensure_ascii=False) + '\n')
    original_resolver = P.data

    def data(name, *a, **kw):
        return dry_input if name == 'student-corrections.json' else original_resolver(name, *a, **kw)

    def context():
        result = Ctx('cmu', out=native_path.parent)
        for step in (census.load, census.reviewed_inputs, census.pi_records, census.index_pis):
            step(result)
        return result

    baseline_ctx = context()
    with patch('requests.sessions.Session.send', side_effect=RuntimeError('Read-only original gather forbids network')):
        S.gather(baseline_ctx)
    baseline_gather = {(pi, person): copy.deepcopy(row) for pi, group in baseline_ctx.stu.items() for person, row in group.items()}
    del baseline_ctx
    ctx = context()
    with patch.object(P, 'data', data), patch('requests.sessions.Session.send', side_effect=RuntimeError('Read-only correction preview forbids network')):
        S.gather(ctx)
    before = {(pi, row['person']): row for pi, rows in native.items() for row in rows}
    baseline_native_differences = [dict(pi=k[0], person=k[1]) for k, row in before.items() if baseline_gather.get(k) != row]
    assert not baseline_native_differences, 'Original gather no longer reproduces every previously native member'
    after = {(pi, person): row for pi, group in ctx.stu.items() for person, row in group.items()}
    intended = {(case['pi'], case['person']): case for case in proposal['cases']}
    programme_groups = S.program_adviser_groups(ctx.stu)
    derived_programme_annotations = []
    checks, unrelated_changes, dropped, unchanged = [], [], [], 0
    for key in sorted(set(baseline_gather) | set(after)):
        previous, current = before.get(key), after.get(key)
        if key not in intended:
            if baseline_gather.get(key) != current:
                unrelated_changes.append(dict(pi=key[0], person=key[1], before=baseline_gather.get(key), after=current))
            else:
                unchanged += 1
            continue
        decision = intended[key]['after_decision']
        if current is None:
            dropped.append(dict(pi=key[0], person=key[1], action=decision['action'], before=previous))
        expected = None
        if decision['action'] == 'replace_relations':
            expected = copy.deepcopy(previous)
            expected.update(relations=decision['relations'], roles=decision['roles'])
            expected['relations'] = copy.deepcopy(expected['relations'])
            for index, relation in enumerate(expected['relations']):
                if S.relation_is_program_advising(relation, programme_groups):
                    if relation.get('weak') != 'program_adviser':
                        derived_programme_annotations.append(dict(pi=key[0], person=key[1], relation=index,
                                                                  rule='R-STU-09', weak='program_adviser'))
                    relation['weak'] = 'program_adviser'
            expected.setdefault('corrections', []).append(dict(action=decision['action'], reason=decision['reason'], evidence=decision.get('evidence')))
        checks.append(dict(pi=key[0], person=key[1], action=decision['action'],
                           expected_after_sha256=digest(expected) if expected else None,
                           actual_after_sha256=digest(current) if current else None,
                           exact_postimage=current == expected,
                           before_student_eligible=links.student_link_role_eligible(previous),
                           after_student_eligible=links.student_link_role_eligible(current) if current else False,
                           after=current))
    result = dict(school='cmu', proposal_sha256=hashlib.sha256(args.proposal.read_bytes()).hexdigest(),
                  native_students_sha256=hashlib.sha256(native_path.read_bytes()).hexdigest(),
                  before_corrections_sha256=hashlib.sha256(correction_path.read_bytes()).hexdigest(),
                  before_count=len(before), after_count=sum(k in before for k in after), unchanged_unrelated_count=unchanged,
                  original_gather_count=len(baseline_gather), proposed_gather_count=len(after),
                  preexisting_gather_only_pairs=[dict(pi=k[0], person=k[1]) for k in sorted(set(baseline_gather) - set(before))],
                  correction_checks=checks, unrelated_changes=unrelated_changes, dropped=dropped,
                  derived_programme_annotations=derived_programme_annotations,
                  programme_adviser_groups=[list(group) for group in sorted(programme_groups)],
                  pending_source_judgments=proposal['pending'], scientific_inputs_changed=False,
                  native_written=False, network_used=False,
                  qualification='The real original and proposed gather/correction guards ran against a scratch-only shared-file substitution. Preexisting raw candidates excluded later by the native weak-link cleanup are compared to their original gather postimages, never counted as new accepted members. Projected native counts omit exactly those preexisting candidates; final native conservation must recheck the real link cleanup. This is a replay, not source approval or a native build; no papers or links were rebuilt.')
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(before=len(before), projected_after=result['after_count'], original_gather=len(baseline_gather), proposed_gather=len(after), reviewed=len(checks),
                          exact_postimages=sum(c['exact_postimage'] for c in checks),
                          unrelated_changes=len(unrelated_changes), drops=len(dropped),
                          pending=len(proposal['pending']))))


if __name__ == '__main__':
    main()
