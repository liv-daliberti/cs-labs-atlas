"""Conserve both within-lab middle-name observations as one proposed new record."""
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    before_path = REPORT / 'proposed-r9-complete-disal-memberships.v1.json'
    assert sha(before_path) == '77ccc708eb7dd24d36f532ae602c4be022318c1a9559a8ed1a802aa29bce8d17'
    result = copy.deepcopy(json.loads(before_path.read_text()))
    full = next(c for c in result['new_membership_cases'] if c['name'] == 'Agatha Ludivine Duranceau')
    short = next(c for c in result['new_membership_cases'] if c['name'] == 'Agatha Duranceau')
    assert full['pi'] == short['pi'] == 'Alcherio Martinoli'
    assert not R.is_recorded(full['name'], R._students('epfl')[full['pi']])
    assert not R.is_recorded(short['name'], R._students('epfl')[full['pi']])
    old_full = copy.deepcopy(full)
    for observation in short['memberships']:
        membership = copy.deepcopy(observation)
        student = membership['student']
        literal_name = student['name']
        student['name'] = full['name']
        student['source_literal_person_name'] = literal_name
        student['reviewed_aliases'] = [literal_name]
        student['alias_evidence'] = [{k: m['student'][k] for k in ('url', 'sha256', 'quote')} for m in old_full['memberships'] + short['memberships']]
        student['note'] += ' Within this PI lab the literal first/family names agree and only the middle token Ludivine is omitted. Established within-lab name policy permits one grouping absent conflicting identity evidence; both source cohorts survive. No shared URI/SCIPER or global identity is claimed. Exact independent approval and actual-gather checks remain required.'
        full['memberships'].append(membership)
    full['original_separate_unapplied_source_cases'] = [old_full, short]
    full['within_lab_name_policy_basis'] = 'same_literal_first_and_family_name_with_omitted_middle_token_no_conflicting_source_identity_found; source facts and exact mutation approval remain distinct'
    result['new_membership_cases'] = [c for c in result['new_membership_cases'] if c is not short]
    result['counts']['proposed_new_people'] = 168
    assert sum(len(c['memberships']) for c in result['new_membership_cases']) == result['counts']['proposed_observations'] == 188
    assert len(result['new_membership_cases']) == 168
    result['prior_unapplied_part'] = dict(file=before_path.name, sha256=sha(before_path), replaced_case_ids=[old_full['case_id'], short['case_id']])
    result['status'] = 'frozen_pending_independent_exact_within_lab_name_source_and_full_gather_review'
    groups = {}
    for c in result['new_membership_cases']:
        groups.setdefault(c['pi'], []).extend(m['student'] for m in c['memberships'])
    assert not validate([dict(pi=pi, students=students) for pi, students in groups.items()], json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text()))
    output = REPORT / 'proposed-r9-complete-disal-memberships.v2.json'
    assert not output.exists()
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=result['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
