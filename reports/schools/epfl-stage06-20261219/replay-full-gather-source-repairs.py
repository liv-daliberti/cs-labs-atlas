"""Read-only virtual-input replay through the real census and student gather."""
import argparse
import collections
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
from pihier import census
from pihier import students as S
from pihier.common import Ctx
from pihier.links import student_role_ok


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--proposal', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    proposal_path, output = Path(args.proposal), Path(args.output)
    assert output.resolve().is_relative_to(P.SCRATCH.resolve()) and not output.exists()
    proposal = json.loads(proposal_path.read_text())
    for binding in proposal['input_bindings'].values():
        assert sha(Path(binding['path'])) == binding['sha256']
    ctx = Ctx('epfl', out=P.data('pis.json', 'epfl').parent)
    census.load(ctx)
    census.reviewed_inputs(ctx)
    census.pi_records(ctx)
    census.index_pis(ctx)
    original_read, original_corrections = S.read, S.corrections
    old_corrections = original_read(P.data('student-corrections.json', root=ctx.here))
    by_digest, appended = {}, []
    for case in proposal['correction_cases']:
        if case['supersedes_existing_correction'] is None:
            appended.append(case['correction'])
        else:
            by_digest[digest(case['supersedes_existing_correction'])] = case['correction']
    combined = [copy.deepcopy(by_digest.get(digest(r), r)) for r in old_corrections] + copy.deepcopy(appended)
    identities = [copy.deepcopy(c['identity_decision']) for c in proposal['identity_cases']]

    def virtual_read(path):
        rows = original_read(path)
        if path.name == 'few-students-evidence.json':
            if 'few_students_store_operations' in proposal:
                replacements = {digest(op['before_record']): op['record'] for op in proposal['few_students_store_operations'] if op['before_record'] is not None}
                rows = [copy.deepcopy(replacements.get(digest(r), r)) for r in rows]
                rows += [copy.deepcopy(op['record']) for op in proposal['few_students_store_operations'] if op['before_record'] is None]
            else:
                rows = rows + copy.deepcopy(proposal['few_students_records'])
        elif path.name == 'student-identity-review.json':
            rows = rows + copy.deepcopy(identities)
        elif path.name == 'student-corrections.json':
            rows = copy.deepcopy(combined)
        return rows

    result = dict(school='epfl', author=proposal['author'], proposal=dict(file=proposal_path.name, sha256=sha(proposal_path)),
                  method='Actual census initialization and students.gather against read-only virtual reviewed inputs: researched, automatic name cleaning/merge, all identity decisions, then exact combined corrections. Stop before source recapture or native output writes.',
                  scientific_inputs_changed=False, native_written=False, independent_approval=False,
                  all_exact_postimages_verified=False, all_new_memberships_verified=False, issues=[])

    class Captured(Exception):
        pass

    def capture(context, groups):
        result['actual_pre_correction_member_count'] = sum(map(len, groups.values()))
        result['preimage_checks'] = []
        for case in proposal['correction_cases']:
            d = case['correction']
            row = groups.get(d['pi'], {}).get(d['student'])
            actual = digest(row) if row else None
            matched = actual == d['expected_member_sha256']
            result['preimage_checks'].append(dict(case_id=case['case_id'], matched=matched,
                                                  expected=d['expected_member_sha256'], actual=actual))
            if not matched:
                result['issues'].append(dict(case_id=case['case_id'], issue='actual_full_gather_preimage_differs', actual_member=row))
        if result['issues']:
            raise Captured
        # Retained earlier corrections must also remain valid after new
        # researched rows and automatic merges. A proposed alternate-name
        # admission can change a member outside the new correction targets.
        for decision in combined:
            if decision.get('school') != 'epfl' or not decision.get('expected_member_sha256'):
                continue
            group = groups.get(decision['pi'], {})
            member = next((r for key, r in group.items() if key == decision['student']
                           or decision['student'] in r.get('merged', [])), None)
            if member is not None and digest(member) != decision['expected_member_sha256']:
                result['issues'].append(dict(pi=decision['pi'], student=decision['student'],
                                              issue='retained_scientific_correction_guard_changed_after_actual_gather',
                                              expected=decision['expected_member_sha256'], actual=digest(member),
                                              actual_member=copy.deepcopy(member)))
        if result['issues']:
            result['proposed_new_ids_absent_after_actual_automatic_merges'] = [
                dict(case_id=c['case_id'], pi=c['pi'], name=c['name'], proposed_id=c['expected_new_student_id'])
                for c in proposal['new_membership_cases']
                if c['expected_new_student_id'] not in groups.get(c['pi'], {})]
            raise Captured
        original_corrections(context, groups)
        for case in proposal['correction_cases']:
            d = case['correction']
            row = groups.get(d['pi'], {}).get(d['student'])
            if d['action'] == 'drop':
                assert row is None
            else:
                assert row['relations'] == d['relations'] and row['roles'] == d['roles']
        checks = []
        for case in proposal['new_membership_cases']:
            row = groups.get(case['pi'], {}).get(case['expected_new_student_id'])
            if row is None:
                result['issues'].append(dict(case_id=case['case_id'], issue='proposed_new_member_not_independently_retained_after_actual_gather'))
                continue
            assert row['name'] == case.get('expected_native_name', case['name']), case['case_id']
            assert row.get('aliases', []) == case.get('expected_native_aliases', []), case['case_id']
            assert len(row['relations']) == len(case['memberships'])
            for relation, membership in zip(row['relations'], case['memberships'], strict=True):
                student = membership['student']
                expected_sources = (S.researched_sources(student) + S.reviewed_additional_sources(student)
                                    + S.reviewed_additional_sources(dict(additional_sources=student.get('alias_evidence', []))))
                expected_relation = dict(type='researched_membership', role=student['role'],
                                         years=student['years'], sources=expected_sources,
                                         **({'auto': True} if student.get('auto') else {}))
                assert relation == expected_relation, (case['case_id'], relation, expected_relation)
            checks.append(dict(case_id=case['case_id'], person=row['person'], name=row['name'],
                               eligible_student=student_role_ok(row), exact_new_relations_verified=True,
                               source_observations=len(row['relations']), postimage_sha256=digest(row)))
        probe = json.loads(Path(proposal['input_bindings']['preimage_probe']['path']).read_text())
        baseline = collections.defaultdict(dict)
        for r in probe['members']:
            baseline[r['pi']][r['student']] = copy.deepcopy(r['pre_correction_member'])
        S.read = lambda path: copy.deepcopy(old_corrections)
        try:
            original_corrections(context, baseline)
        finally:
            S.read = virtual_read
        affected = {(c['correction']['pi'], c['correction']['student']) for c in proposal['correction_cases']}
        for case in proposal['identity_cases']:
            d = case['identity_decision']
            affected.update((d['pi'], d[k][0]) for k in ('a', 'b'))
        unchanged = 0
        for pi, records in baseline.items():
            for sid, row in records.items():
                if (pi, sid) not in affected:
                    if groups.get(pi, {}).get(sid) != row:
                        result['issues'].append(dict(pi=pi, student=sid, issue='outside_target_actual_member_changed'))
                    else:
                        unchanged += 1
        drops = sum(c['correction']['action'] == 'drop' for c in proposal['correction_cases'])
        result.update(all_exact_postimages_verified=True, all_new_memberships_verified=len(checks) == len(proposal['new_membership_cases']),
                      new_membership_checks=checks,
                      counts=dict(raw_preimages=len(probe['members']), baseline_members=sum(map(len, baseline.values())),
                                  guarded_corrections=len(proposal['correction_cases']), within_lab_merges=len(identities),
                                  scope_drops=drops, new_people=len(checks), eligible_new_students=sum(c['eligible_student'] for c in checks),
                                  post_correction_members=sum(map(len, groups.values())), unaffected_members_verified_byte_equivalent=unchanged))
        raise Captured

    S.read, S.corrections = virtual_read, capture
    try:
        S.gather(ctx)
    except Captured:
        pass
    finally:
        S.read, S.corrections = original_read, original_corrections
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), issues=len(result['issues']), counts=result.get('counts'))), flush=True)
    assert not result['issues'], 'Preserved failed full-gather replay; no scientific or native inputs changed'


if __name__ == '__main__':
    main()
