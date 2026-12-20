"""Retain source-positive remote/project/intern members without degree inference."""
import copy
import hashlib
import json
import runpy
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))
TEXTS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def proof(p):
    key = p['url'], p['sha256']
    if key not in TEXTS:
        v = H['original'](*key)
        assert v, key
        TEXTS[key] = R.page_text(v['raw'])
    assert R.norm_text(p['quote']) in TEXTS[key], p
    return {k: p[k] for k in ('url', 'sha256', 'quote')}


def main():
    worksheet_path = BASE / 'final-recall-r9.root-filled.json'
    assert sha(worksheet_path) == '7813b64152599d7911740c1433703c0e1bd058134967671ec503cb2ea83239da'
    worksheet = json.loads(worksheet_path.read_text())
    assert worksheet['binds'] == R.bindings('epfl')
    native = R._students('epfl')
    raw = {(r['pi'], r['student']): r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']}
    raw_by_pi = {}
    for (pi, _), r in raw.items():
        raw_by_pi.setdefault(pi, []).append(r['pre_correction_member'])
    active = list(E.find('epfl', 'student-corrections.json'))
    cases, corrections, holds = [], [], []

    def admission(pi, student, source_fact):
        name = student['name']
        assert not R.is_recorded(name, native.get(pi, [])), (pi, name)
        if R.is_recorded(name, raw_by_pi.get(pi, [])):
            holds.append(dict(pi=pi, name=name, reason='Existing compatible raw record protected; no duplicate.', source_fact=source_fact))
            return
        sid = S.external_member_id('epfl', pi, name, lab_scoped=True)
        cases.append(dict(case_id=f'{pi}|{sid}|R9-qualified-membership', pi=pi, name=name, expected_new_student_id=sid, memberships=[dict(student=student)], source_facts=source_fact))

    row = next(x for x in worksheet['sample'] if x['pi'] == 'Sandro Carrara')
    pi = row['pi']
    full_class = [x for x in row['listed'] if x['section'] == 'other']
    assert len(full_class) == 24
    for entry in full_class:
        if max(entry['years']) < 2016:
            holds.append(dict(pi=pi, source_fact=entry, reason='Positive before-window source association, no2016–26 episode inferred.'))
            continue
        years = [entry['years'][0], entry['years'][-1]] if len(entry['years']) > 1 else entry['years']
        sources = [proof(dict(url=row['page']['url'], sha256=row['page']['sha256'], quote=q)) for q in [entry['source_quote'], entry['source_heading'], 'Other Students', 'Sandro Carrara']]
        qualification = 'Explicit remote/Guest doctoral-student association with this owned PI group. Generic student membership preserves student status; the compound heading does not identify an individual visiting subtype, permanent EPFL doctoral programme, degree home, campus presence or conferral. Printed association period is retained; no inferred personal programme span.'
        student = dict(name=entry['name'], role='student', years=years, relationship='membership', lab_scoped_identity=True, **sources[0], additional_sources=sources[1:], source_role_literal=entry['source_heading'], years_basis='source_printed_remote_or_guest_group_association_period', programme_span_not_asserted=True, degree_conferral_not_asserted=True, permanent_EPFL_doctoral_programme_not_asserted=True, note=qualification)
        matches = [r for r in native[pi] if R.is_recorded(entry['name'], [r])]
        assert len(matches) <= 1
        if not matches:
            admission(pi, student, entry)
            continue
        member = matches[0]
        assert R.name_tokens(member['name']) == R.name_tokens(entry['name']), (member['name'], entry['name'])
        pre = raw[pi, member['person']]
        replace = [r for r in member['relations'] if r.get('role_withheld') and r.get('role') is None and any(s.get('sha256') == row['page']['sha256'] for s in r['sources'])]
        assert len(replace) == 1, member['name']
        rels = [copy.deepcopy(r) for r in member['relations'] if r not in replace]
        rels.append(dict(type='researched_membership', role='student', years=years, sources=sources, source_role_literal=entry['source_heading'], remote_or_guest_subtype_unresolved=True, permanent_EPFL_doctoral_programme_not_asserted=True, degree_home_not_asserted=True, degree_conferral_not_asserted=True, programme_span_not_asserted=True, years_basis=student['years_basis']))
        old = [x for x in active if x[-1].get('pi') == pi and x[-1].get('student') in [member['person']] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        decision = dict(school='epfl', pi=pi, student=member['person'], action='replace_relations', expected_member_sha256=pre['expected_member_sha256'], relations=rels, roles=list(dict.fromkeys(r.get('role') or 'member' for r in rels)), reason=qualification, evidence=[s for r in rels for s in r['sources']], source_holds=[dict(held_relation=r, reason='Earlier withholding of all student status superseded only by generic student status, with narrower subtype still unresolved.') for r in replace])
        corrections.append(dict(case_id=f'{pi}|{member["person"]}|R9-remote-guest-student', name=member['name'], correction=decision, R9_native_member=member, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=old[0][0] if old else None, supersedes_existing_correction=old[0][-1] if old else None, source_facts=entry))
    fact_path = REPORT / 'independent-r9-precision-error-source-class-facts.json'
    assert sha(fact_path) == 'cf1f6887e81ab45690efb9305d87c10e783751d8cb006de41a92025dbb4adda3'
    facts = json.loads(fact_path.read_text())
    for f in facts['findings']:
        number = int(f['finding_id'].rsplit('-', 1)[-1])
        if number not in {35, 36, 47, 48, 49, 50, 81}:
            continue
        if number == 81:
            name = f['facts']['source_literal_name']
            obs = next(o for o in f['source_observations'] if o.get('current_or_former') == 'current' and o['observed_year'] == 2026 and 'EDIC' in o['quote'])
            years, role = [2026], 'project_student'
        else:
            name = f['name']
            obs = f['source_observations'][0]
            years = f['supported_years']
            role = 'intern' if number in {47, 48, 49} else 'member'
        p = proof(dict(url=obs['url'], sha256=obs['version_sha256'], quote=obs['quote']))
        heading = proof(dict(url=obs['url'], sha256=obs['version_sha256'], quote=obs['section']))
        student = dict(name=name, role=role, years=years, relationship='membership', lab_scoped_identity=True, **p, additional_sources=[heading], source_role_literal=obs['section'], years_basis='explicit_person_local_printed_year' if number != 81 else 'actual_current_EDIC_project_roster_original_point', programme_span_not_asserted=True, degree_conferral_not_asserted=True, note=f.get('qualification', f.get('facts', {}).get('qualification', '')))
        if role == 'member':
            student['student_status_unresolved'] = True
        admission(f['pi'], student, f)
    groups = {}
    for case in cases:
        groups.setdefault(case['pi'], []).extend(m['student'] for m in case['memberships'])
    assert not validate([dict(pi=pi, students=students) for pi, students in groups.items()], json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text()))
    assert not validate([c['correction'] for c in corrections], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    output = REPORT / 'proposed-r9-qualified-student-memberships.v1.json'
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_exhaustive_source_identity_scope_and_exact_independent_review', input_bindings=dict(independent_source_facts=dict(path=str(fact_path), sha256=sha(fact_path)), original_root_worksheet=dict(path=str(worksheet_path), sha256=sha(worksheet_path)), native=R.bindings('epfl')), new_membership_cases=cases, correction_cases=corrections, source_holds=holds, counts=dict(proposed_new_people=len(cases), proposed_observations=sum(len(c['memberships']) for c in cases), corrections=len(corrections), full_remote_guest_class_read=len(full_class), source_holds=len(holds)), scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
