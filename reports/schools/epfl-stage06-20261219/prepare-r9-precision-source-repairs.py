"""Prepare guarded whole-member repairs from the independently read R9 classes."""
import copy
import hashlib
import json
import runpy
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = REPORT / 'proposed-r9-precision-source-repairs.v1.json'
    assert not output.exists(), 'Preserve all frozen proposals'
    fact_path = REPORT / 'independent-r9-precision-error-source-class-facts.json'
    facts = json.loads(fact_path.read_text())
    assert file_sha(fact_path) == 'cf1f6887e81ab45690efb9305d87c10e783751d8cb006de41a92025dbb4adda3'
    native_path = P.data('students.json', 'epfl')
    native = {(pi, row['person']): row for pi, group in R._students('epfl').items() for row in group}
    probe_path = BASE / 'all-member-preimages-r9-repair-inputs.json'
    probe = json.loads(probe_path.read_text())
    raw = {(r['pi'], r['student']): r for r in probe['members']}
    active = list(E.find('epfl', 'student-corrections.json'))
    cases = {}
    protected = []
    holds = []

    def state(finding):
        key = finding['pi'], finding['person']
        old = native[key]
        assert digest(old) == finding['native_full_row_sha256'], key
        for selector in finding.get('relation_selectors', []):
            assert old['relations'][selector['relation_index']] == selector['relation']
        if key not in cases:
            rows = [x for x in active if x[-1].get('pi') == key[0] and x[-1].get('student') in [key[1]] + raw[key]['pre_correction_member'].get('merged', [])]
            assert len(rows) <= 1, key
            cases[key] = dict(pi=key[0], student=key[1], name=old['name'], pre_correction_member=raw[key]['pre_correction_member'], expected_member_sha256=raw[key]['expected_member_sha256'], R9_native_member=old, desired_relations=copy.deepcopy(old['relations']), supersedes_evidence_id=rows[0][0] if rows else None, supersedes_existing_correction=rows[0][-1] if rows else None, source_finding_ids=[], source_holds=[])
        case = cases[key]
        if finding['finding_id'] not in case['source_finding_ids']:
            case['source_finding_ids'].append(finding['finding_id'])
        return case

    def proof(observation, quote=None):
        url, sha = observation['url'], observation['version_sha256']
        quote = observation['quote'] if quote is None else quote
        v = H['original'](url, sha)
        assert v and R.norm_text(quote) in R.page_text(v['raw']), (url, sha, quote)
        return dict(url=url, sha256=sha, quote=quote)

    def episode(role, years, obs, basis):
        sources = [proof(obs)]
        if obs.get('section'):
            sources.append(proof(obs, obs['section']))
        return dict(type='researched_membership', role=role, years=years, sources=sources, years_basis=basis, programme_span_not_asserted=True, degree_conferral_not_asserted=True)

    def remove_class(case, finding):
        originals = [x['relation'] for x in finding.get('relation_selectors', []) if x.get('class_source')]
        case['desired_relations'] = [r for r in case['desired_relations'] if r not in originals]
        case['source_holds'].extend(dict(held_relation=r, why='Superseded source interpretation; retained as provenance, not a supported active role/date claim.') for r in originals)

    def append(case, relation):
        if relation not in case['desired_relations']:
            case['desired_relations'].append(relation)

    def current_points(case, finding, role, sections=None):
        seen = set()
        for obs in finding['source_observations']:
            if obs.get('current_or_former') != 'current' or (sections is not None and obs['section'] not in sections):
                continue
            year = obs['observed_year']
            if (role, year) in seen:
                continue
            seen.add((role, year))
            append(case, episode(role, [year], obs, 'actual_original_current_roster_observation_only'))
        assert seen, finding['finding_id']

    for finding in facts['findings']:
        disposition = finding['disposition']
        if disposition in {'printed_interval_supported', 'source_person_local_year_supported'}:
            protected.append(dict(finding_id=finding['finding_id'], pi=finding['pi'], person=finding.get('person'), disposition='Retain supported source episode unchanged.'))
            continue
        if disposition == 'source_proven_wrong_person_local_period':
            case = state(finding)
            remove_class(case, finding)
            obs = next(o for o in finding['source_observations'] if o.get('current_or_former') == 'former' and finding['facts']['source_printed_period'] in o['quote'])
            append(case, episode(finding['facts']['source_role'], finding['facts']['supported_year_interval'], obs, 'explicit_person_local_former_group_interval_not_conferral'))
        elif disposition == 'source_proven_wrong_person_local_year':
            case = state(finding)
            remove_class(case, finding)
            year = finding['facts']['own_printed_year']
            obs = next(o for o in reversed(finding['source_observations']) if o.get('kind') == 'two_row_former_table_card')
            if year >= 2016:
                append(case, episode('postdoc', [year], obs, 'own_name_TR_plus_own_following_date_TR'))
            else:
                case['source_holds'].append(dict(source_facts=proof(obs), actual_printed_year=year, why='Positive former postdoc2015, outside2016–26. Does not establish absence of any other episode; native2016 date is unsupported.'))
        elif disposition == 'source_proven_wrong_EPFL_postdoc_category':
            case = state(finding)
            remove_class(case, finding)
            role = finding['facts']['supported_role']
            section = {'intern': 'Interns', 'masters': 'Master Thesis (MLO) Students', 'student': 'Research Scholar Students'}[role]
            current_points(case, finding, role, {section})
        elif disposition == 'narrow_postdoc_role_not_established_by_mixed_staff_heading':
            case = state(finding)
            remove_class(case, finding)
            current_points(case, finding, 'research_staff', {'Post-docs & Research staff'})
        elif disposition == 'additional_explicit_historical_postdoc_episode':
            case = state(finding)
            obs = next(o for o in finding['source_observations'] if o.get('current_or_former') == 'former' and 'Post-doc' in o['section'] and '2022' in o['quote'] and '2023' in o['quote'])
            append(case, episode('postdoc', [2022, 2023], obs, 'explicit_historical_former_postdoc_interval'))
        elif disposition == 'additional_positive_historical_doctoral_points':
            case = state(finding)
            current_points(case, finding, 'phd')
        elif disposition == 'visitor_student_status_source_reconciliation_lead':
            case = state(finding)
            role = 'student' if finding['name'] == 'Duncan Zauss' else 'phd'
            current_points(case, finding, role)
        elif disposition == 'compatible_generic_student_typing_lead':
            case = state(finding)
            remove_class(case, finding)
            current_points(case, finding, 'student')
        elif disposition == 'separate_later_engineer_episode':
            case = state(finding)
            current_points(case, finding, 'research_staff', {'Research Software Engineers'})
        elif disposition == 'masters_to_doctoral_source_observation_transition':
            case = state(finding)
            remove_class(case, finding)
            current_points(case, finding, 'masters', {'Master Thesis (MLO) Students'})
            current_points(case, finding, 'phd', {'PhD Students'})
        elif disposition == 'separate_masters_and_later_staff_observations':
            case = state(finding)
            remove_class(case, finding)
            current_points(case, finding, 'masters', {'Master Thesis (MLO) Students'})
            current_points(case, finding, 'research_staff', {'Research Software Engineers'})
        elif disposition in {'EDIC_project_degree_level_and_alias_qualification', 'EDIC_project_source_label_preservation'}:
            case = state(finding)
            remove_class(case, finding)
            selected = dict(finding, source_observations=[o for o in finding['source_observations'] if o.get('current_or_former') == 'current' and 'EDIC' in o['quote']])
            current_points(case, selected, 'project_student', {'PhD Students'})
        elif disposition == 'historical_current_postdoc_points_supported':
            case = state(finding)
            remove_class(case, finding)
            current_points(case, finding, 'postdoc', {'Postdoctoral Researchers'})
        elif disposition == 'historical_interns_preserved_later_iGH_host_held':
            case = state(finding)
            remove_class(case, finding)
            current_points(case, finding, 'intern', {'Interns'})
            case['source_holds'].append(dict(source_finding_id=finding['finding_id'], why='Later iGH/LiGHT staff context is not automatically a new Jaggi host/advising episode. Preserve genuine MLO intern2022 and2024 points separately.'))
        else:
            holds.append(finding)
    finalized = []
    for key, case in sorted(cases.items()):
        relations = case.pop('desired_relations')
        decision = dict(school='epfl', pi=key[0], student=key[1], action='replace_relations' if relations else 'drop', expected_member_sha256=case['expected_member_sha256'], reason='Complete R9 source-class repair: person-local roles/dates only, independently supported other episodes retained. Old interpretations and source/identity uncertainties remain qualified provenance.', evidence=[s for r in relations for s in r['sources']])
        if relations:
            decision.update(relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)))
        if case['source_holds']:
            decision['source_holds'] = case['source_holds']
        if not decision['evidence']:
            decision['evidence'] = [x['source_facts'] for x in case['source_holds'] if 'source_facts' in x]
        case.update(case_id=f'{key[0]}|{key[1]}|R9-source-class', correction=decision)
        finalized.append(case)
    schema = json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in finalized], schema)
    payload = dict(school='epfl', status='frozen_pending_exhaustive_independent_exact_review_not_mutation_approval', author='codex-epfl-stage06-20261219', native_round='R9', input_bindings=dict(students=dict(path=str(native_path), sha256=file_sha(native_path)), preimage_probe=dict(path=str(probe_path), sha256=file_sha(probe_path)), source_facts=dict(path=str(fact_path), sha256=file_sha(fact_path))), correction_cases=finalized, protected_supported_findings=protected, qualified_uncompiled_findings=holds, five_compatible_precision_leads=facts['five_compatible_precision_leads'], scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(corrections=len(finalized), protected=len(protected), qualified_uncompiled=len(holds), output=str(output), sha256=file_sha(output))))


if __name__ == '__main__':
    main()
