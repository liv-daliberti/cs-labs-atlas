"""Retain positive dated project entries without inventing canonical aliases."""
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    before_path = REPORT / 'proposed-r9-complete-biorob-project-memberships.v1.json'
    assert sha(before_path) == '6310cd29258823fa7f51278cf3f10a26bab4b67b6dde4b1f8187d097df996f45'
    result = copy.deepcopy(json.loads(before_path.read_text()))
    assert result['native_bindings'] == R.bindings('epfl')
    pi = 'Auke Ijspeert'
    native = R._students('epfl')[pi]
    raw = [r['pre_correction_member'] for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members'] if r['pi'] == pi]
    targets = {'Yi Zhou (Celinna) Ju', 'Rodrigo Martins Silviera'}
    held = [h for h in result['source_holds'] if h['source_entry']['name'] in targets]
    assert len(held) == 2 and all(not h.get('compatible_candidates') for h in held)
    template = result['new_membership_cases'][0]['memberships'][0]['student']
    for hold in held:
        obs = hold['source_entry']
        name = obs['name']
        assert not R.is_recorded(name, native) and not R.is_recorded(name, raw)
        student = copy.deepcopy(template)
        student.update(name=name, role=obs['role'], years=obs['academic_year_endpoints'], **obs['proofs'][0], additional_sources=obs['proofs'][1:] + copy.deepcopy(template['additional_sources'][2:]), source_role_literal=obs['source_project_type'], source_academic_year=obs['source_cohort'])
        student['note'] += ' This dated literal project/internship name has no compatible existing raw/native record. Possible unadmitted short-name/typo forms on an undated parent page remain separate alias questions; they do not negate this positive dated project observation. No guessed spelling, global alias or extra person for the parent form is introduced.'
        sid = S.external_member_id('epfl', pi, name, lab_scoped=True)
        result['new_membership_cases'].append(dict(case_id=f'{pi}|{sid}|R9-complete-BioRob-projects', pi=pi, name=name, expected_new_student_id=sid, memberships=[dict(student=student)], source_facts=[obs], prior_unapplied_hold=hold))
    result['source_holds'] = [h for h in result['source_holds'] if h not in held]
    result['unadmitted_parent_alias_qualification_leads'] = [dict(literal_accepted_project_name=h['source_entry']['name'], former_parent_form='Celinna Ju' if h['source_entry']['name'].startswith('Yi ') else 'Rodrigo Martins Silveira', qualification='No second parent-form admission or guessed canonical spelling/identity. The positive dated project record is represented once; alias resolution remains separate.') for h in held]
    result['prior_unapplied_part'] = dict(file=before_path.name, sha256=sha(before_path), unchanged_new_person_cases=len(json.loads(before_path.read_text())['new_membership_cases']))
    result['counts'].update(proposed_new_people=159, proposed_observations=161, held_observations=178)
    assert len(result['new_membership_cases']) == 159
    assert len({c['expected_new_student_id'] for c in result['new_membership_cases']}) == 159
    assert result['new_membership_cases'][:157] == json.loads(before_path.read_text())['new_membership_cases']
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    assert not validate([dict(pi=pi, students=[m['student'] for c in result['new_membership_cases'] for m in c['memberships']])], schema)
    output = REPORT / 'proposed-r9-complete-biorob-project-memberships.v2.json'
    assert not output.exists()
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=result['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
