"""Prepare complete independently read DLAB/AIMM and LIGHT roster omissions."""
import hashlib
import json
import os
import runpy
from pathlib import Path

import atlas_paths as P
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))
TEXTS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def proof(source):
    key = source['url'], source['sha256']
    if key not in TEXTS:
        v = H['original'](*key)
        assert v, key
        TEXTS[key] = R.page_text(v['raw'])
    assert R.norm_text(source['quote']) in TEXTS[key], source
    return {k: source[k] for k in ('url', 'sha256', 'quote')}


def main():
    facts_path = REPORT / 'independent-r9-dlab-aimm-csft-source-facts.json'
    assert sha(facts_path) == 'd64b54d081d0d5a01057bb1f5ed5de6f162742d6c17471d627d4ba0028158f31'
    facts = json.loads(facts_path.read_text())
    # Independent report binds exact original bytes; rehash them locally too.
    for receipt in facts['source_receipts'] + facts['verified_recovered_owner_profile_metadata']:
        raw = Path(receipt['raw_path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == receipt['sha256']
        TEXTS[receipt['url'], receipt['sha256']] = R.page_text(raw)
    native = R._students('epfl')
    raw = json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']
    raw_by_pi = {}
    for row in raw:
        raw_by_pi.setdefault(row['pi'], []).append(row['pre_correction_member'])
    owners = {}
    for item in facts['verified_recovered_owner_profile_metadata']:
        owners.setdefault(item['pi'], dict(url=item['url'], sha256=item['sha256'], quote=item['quotes'][1]))
    cases, held = [], []

    def new_case(pi, name, observations, source_facts):
        assert not R.is_recorded(name, native.get(pi, [])), (pi, name)
        if R.is_recorded(name, raw_by_pi.get(pi, [])):
            held.append(dict(pi=pi, name=name, reason='Compatible raw preimage protected; no duplicate new admission.', source_facts=source_facts))
            return
        sid = S.external_member_id('epfl', pi, name, lab_scoped=True)
        memberships = []
        for obs in observations:
            role = obs['canonical_role_lead']
            if role == 'summer_programme_visitor_student_role_candidate':
                role = 'member'
            assert role in {'masters', 'undergraduate', 'intern', 'project_student', 'student', 'member', 'phd'}, (name, role)
            years = obs['source_safe_membership_point_years']
            assert years and all(2016 <= y <= 2026 for y in years)
            p = proof(obs['source'])
            additional = [proof(obs['role_heading_source']), proof(obs['time_or_section_source']), proof(owners[pi])]
            student = dict(name=name, role=role, years=years, relationship='membership', lab_scoped_identity=True, **p, additional_sources=additional, source_role_literal=obs['literal_role_or_heading'], source_time_literal=obs['section'], years_basis='source_stated_lab_endpoint_point_not_conferral_or_start' if obs.get('endpoint_is_not_conferral_or_start') else 'actual_owned_current_roster_observation_only', programme_span_not_asserted=True, degree_conferral_not_asserted=True, degree_home_not_inferred_from_lab_membership=True, note=obs['qualification'])
            if role == 'member':
                student.update(student_status_unresolved=True, note=student['note'] + ' SUMMER@EPFL Visitor is retained as generic hosted member; no student/doctoral/degree subtype inferred from programme branding.')
            if student not in [m['student'] for m in memberships]:
                memberships.append(dict(student=student))
        assert memberships
        cases.append(dict(case_id=f'{pi}|{sid}|R9-complete-plain-roster', pi=pi, name=name, expected_new_student_id=sid, memberships=memberships, source_facts=source_facts))

    for key in ('DLAB_missing_student_name_leads', 'AIMM_missing_current_name_leads'):
        for lead in facts[key]:
            new_case(lead['pi'], lead['literal_name'], lead['source_observations'], lead)
    # LIGHT cards explicitly print EPFL and their own project/MSc role.
    worksheet_path = BASE / 'final-recall-r9.root-filled.json'
    assert sha(worksheet_path) == '7813b64152599d7911740c1433703c0e1bd058134967671ec503cb2ea83239da'
    worksheet = json.loads(worksheet_path.read_text())
    assert worksheet['binds'] == R.bindings('epfl')
    row = next(x for x in worksheet['sample'] if x['pi'] == 'Mary-Anne Hartley')
    omission_path = BASE / 'recall-r9-omission-source-facts.json'
    missing = next(x for x in json.loads(omission_path.read_text())['entries'] if x['pi'] == row['pi'])['missing']
    owner = next(v for v in H['versions'](row['pi']) if v['sha256'] == 'ae1177fc89ee0f763834420415e8e393816aee58256363719bf374f08d12b910')
    owners[row['pi']] = dict(url=owner['url'], sha256=owner['sha256'], quote='EPFL IC IINFCOM LIGHT')
    owner_link = proof(dict(url=owner['url'], sha256=owner['sha256'], quote='https://www.light-laboratory.org/'))
    director = proof(dict(**{k: row['page'][k] for k in ('url', 'sha256')}, quote='Annie (Mary-Anne) Hartley Director'))
    assert len(missing) == 45
    for entry in missing:
        assert 'EPFL' in entry['source_quote']
        src = dict(**{k: row['page'][k] for k in ('url', 'sha256')}, quote=entry['source_quote'])
        obs = dict(canonical_role_lead=entry['role'], source_safe_membership_point_years=entry['years'], source=src, role_heading_source=dict(**{k: src[k] for k in ('url', 'sha256')}, quote=entry['source_role']), time_or_section_source=dict(**{k: src[k] for k in ('url', 'sha256')}, quote=entry['source_heading']), literal_role_or_heading=entry['source_role'], section=entry['source_heading'], qualification='Own source card explicitly states EPFL project/MSc role. Current lab membership at the actual2026 observation only; no personal adviser, programme start/end or conferral inferred. Clinical/technology/innovation direction is not an additional faculty PI.')
        new_case(row['pi'], entry['name'], [obs], entry)
        for case in cases[-1:]:
            if (case['pi'], case['name']) == (row['pi'], entry['name']):
                for m in case['memberships']:
                    m['student']['additional_sources'].extend([owner_link, director])
    groups = {}
    for case in cases:
        groups.setdefault(case['pi'], []).extend(m['student'] for m in case['memberships'])
    schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    assert not validate([dict(pi=pi, students=students) for pi, students in groups.items()], schema)
    assert len({(c['pi'], c['expected_new_student_id']) for c in cases}) == len(cases)
    output = Path(os.environ.get('EPFL_PROPOSAL_OUT', REPORT / 'proposed-r9-complete-plain-roster-memberships.v1.json'))
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_exhaustive_source_identity_scope_and_exact_independent_review', input_bindings=dict(independent_plain_source_facts=dict(path=str(facts_path), sha256=sha(facts_path)), root_original_worksheet=dict(path=str(worksheet_path), sha256=sha(worksheet_path)), omission_source_facts=dict(path=str(omission_path), sha256=sha(omission_path)), native=R.bindings('epfl')), new_membership_cases=cases, source_holds=held + facts['identity_and_partial_name_holds'], counts=dict(proposed_new_people=len(cases), proposed_observations=sum(len(c['memberships']) for c in cases), PIs=len(groups), source_holds=len(held) + len(facts['identity_and_partial_name_holds'])), qualification='Raw source facts only. No recall or precision verdict transfers, no exact approval. Whole-group evidence-store API operations and complete full-gather identity/guard/conservation replay required before application.', scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
