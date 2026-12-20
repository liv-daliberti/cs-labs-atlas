"""Revise the rejected exact part; preserve every V1 byte and supported episode."""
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def proof(obs, quote=None):
    v = H['original'](obs['url'], obs['version_sha256'])
    q = obs['quote'] if quote is None else quote
    assert v and R.norm_text(q) in R.page_text(v['raw'])
    return dict(url=obs['url'], sha256=obs['version_sha256'], quote=q)


def main():
    old_path = REPORT / 'proposed-r9-precision-source-repairs.v1.json'
    review_path = REPORT / 'independent-r9-precision-source-repairs-part-review.v1.json'
    output = REPORT / 'proposed-r9-precision-source-repairs.v2.json'
    assert not output.exists()
    assert sha(old_path) == '4b16b22dc229ab521dd4222605f349c82603b3e5f3baa988fdae78c015a50b3e'
    assert sha(review_path) == '2f4392cd11c8a9b609d4e9051ec1ac049881756cf3f7e6948bf9d27662198442'
    review = json.loads(review_path.read_text())
    assert review['decision'].startswith('reject')
    before = json.loads(old_path.read_text())
    result = copy.deepcopy(before)
    facts = json.loads((REPORT / 'independent-r9-precision-error-source-class-facts.json').read_text())
    by_name = {}
    for f in facts['findings']:
        by_name.setdefault(f.get('name'), []).append(f)
    wanted = {'Abolfazl Ghasemzadeh': 2023, 'Duncan Zauss': 2021, 'Jifeng Wang': 2023, 'Ting Zhang': 2023}
    changed = []
    for case in result['correction_cases']:
        if case['name'] not in wanted:
            continue
        year = wanted[case['name']]
        rels = [r for r in case['correction']['relations'] if r.get('years') == [year] and r.get('years_basis') == 'actual_original_current_roster_observation_only' and r.get('role') in ('phd', 'student')]
        assert len(rels) == 1, case['name']
        rel = rels[0]
        observations = [o for f in by_name[case['name']] for o in f['source_observations']]
        former = [o for o in observations if o.get('current_or_former') == 'former' and 'visitor' in o.get('section', '').lower() and str(year) in o['quote']]
        assert former
        obs = former[-1]
        rel.update(role='visiting', years_basis='actual_student_observation_during_explicit_person_local_visit', permanent_EPFL_doctoral_programme_not_asserted=True, literal_observed_role_source_preserved=True)
        for p in [proof(obs), proof(obs, obs['section'])]:
            if p not in rel['sources']:
                rel['sources'].append(p)
        case['correction']['roles'] = list(dict.fromkeys(r.get('role') or 'member' for r in case['correction']['relations']))
        case['correction']['reason'] += ' The exact archived student observation falls within this person’s explicit visit; canonical visiting applies only to that point, retaining earlier generic visitor periods and literal student titles.'
        case['independent_required_revision'] = dict(review_file=review_path.name, review_sha256=sha(review_path), qualification='No permanent EPFL PhD or unobserved-years student inference.')
        changed.append(case['name'])
    assert set(changed) == set(wanted)
    # Full-name identity remains separate from the unresolved short-name
    # postdoc. Its own Scientist cards independently support staff points.
    f = next(x for x in facts['findings'] if x['finding_id'] == 'R9-CLASS-032')
    key = f['pi'], f['person']
    native = R._students('epfl')
    row = next(r for r in native[key[0]] if r['person'] == key[1])
    raw = next(r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members'] if (r['pi'], r['student']) == key)
    old = [r for r in E.find('epfl', 'student-corrections.json') if r[-1].get('pi') == key[0] and r[-1].get('student') in [key[1]] + raw['pre_correction_member'].get('merged', [])]
    assert len(old) <= 1
    remove = [s['relation'] for s in f['relation_selectors'] if s.get('class_source')]
    rels = [copy.deepcopy(r) for r in row['relations'] if r not in remove]
    seen = set()
    for obs in f['source_observations']:
        if obs.get('current_or_former') != 'current' or obs['observed_year'] in seen:
            continue
        seen.add(obs['observed_year'])
        rels.append(dict(type='researched_membership', role='research_staff', years=[obs['observed_year']], sources=[proof(obs), proof(obs, obs['section'])], years_basis='actual_full_name_Scientist_card_observation_only', programme_span_not_asserted=True))
    assert seen == {2023, 2025}
    decision = dict(school='epfl', pi=key[0], student=key[1], action='replace_relations', expected_member_sha256=raw['expected_member_sha256'], relations=rels, roles=list(dict.fromkeys(r.get('role') or 'member' for r in rels)), reason='Full-name Scientist observations support research staff2023 and2025, not a narrow postdoc interval. The differently spelled short-name postdoc record and its explicit2022–25 period remain separate; no unsupported identity merge or degree inference.', evidence=[s for r in rels for s in r['sources']], source_holds=[dict(held_relation=r, why='Mixed Post-docs & Research staff heading does not override this full-name person’s own Scientist title.') for r in remove])
    result['correction_cases'].append(dict(case_id=f'{key[0]}|{key[1]}|R9-source-class', name=row['name'], correction=decision, R9_native_member=row, pre_correction_member=raw['pre_correction_member'], expected_member_sha256=raw['expected_member_sha256'], supersedes_evidence_id=old[0][0] if old else None, supersedes_existing_correction=old[0][-1] if old else None, source_finding_ids=[f['finding_id']], independent_required_revision=dict(review_file=review_path.name, review_sha256=sha(review_path))))
    result['qualified_uncompiled_findings'] = [x for x in result['qualified_uncompiled_findings'] if x['finding_id'] != f['finding_id']]
    result.update(previous_rejected_proposal=dict(file=old_path.name, sha256=sha(old_path)), required_independent_rejection=dict(file=review_path.name, sha256=sha(review_path)), revised_visitor_points=changed, source_qualification_added=f['finding_id'], status='frozen_pending_new_exact_independent_review_not_approved')
    schema = json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in result['correction_cases']], schema)
    assert len(result['correction_cases']) == 56
    for old_case in before['correction_cases']:
        new_case = next(c for c in result['correction_cases'] if c['case_id'] == old_case['case_id'])
        if old_case['name'] not in wanted:
            assert new_case == old_case
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(corrections=56, unchanged_supported_V1_cases=51, revised_visitor_points=changed, added_full_name_staff_case=key, sha256=sha(output))))


if __name__ == '__main__':
    main()
