"""Apply independent profile role and existing-identity facts to an unapplied part."""
import copy
import hashlib
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    before_path = REPORT / 'proposed-r9-owned-profile-memberships.v1.json'
    facts_path = REPORT / 'independent-r9-direct-unit-and-profile-source-facts.json'
    assert sha(before_path) == '6e6bfb5704abedbd1fb875943d5c0221f72bc24ee9f8634868ef79444059e409'
    assert sha(facts_path) == '354707b06b93109191f292231025a424fc1a347f90095bf69307d6b5d2b48be2'
    before, facts = json.loads(before_path.read_text()), json.loads(facts_path.read_text())
    assert {name: item['sha256'] for name, item in facts['native_bindings'].items()} == R.bindings('epfl')
    originals = {}
    for receipt in facts['original_source_receipts']:
        raw = Path(receipt['raw_path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == receipt['sha256']
        originals[receipt['url'], receipt['sha256']] = (raw.decode('utf-8', errors='replace'), R.page_text(raw))

    def proof(url, digest, quote):
        text, visible = originals[url, digest]
        assert R.norm_text(quote) in R.norm_text(text) or R.norm_text(quote) in visible, (url, digest, quote)
        return dict(url=url, sha256=digest, quote=quote)

    raw = {(r['pi'], r['student']): r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']}
    current = list(E.find('epfl', 'student-corrections.json'))
    cases, corrections, protected = [], [], []
    for index, old in enumerate(before['new_membership_cases']):
        fact = facts['owned_profile_case_source_facts'][index]
        assert (fact['pi'], fact['name']) == (old['pi'], old['name'])
        kind = fact['factual_disposition']
        if kind == 'protected_existing_expanded_name_candidate_identity_hold':
            protected.append(dict(original_unapplied_case=old, independent_source_facts=fact, qualification='Preserve existing short-name doctoral member; positive full-name source remains an unresolved identity-protection lead. No second admission, forced alias or negative history.'))
            continue
        if kind == 'verified_existing_identity_no_new_person':
            row = fact['protected_compatible_existing_R9_records'][0]
            pi, sid = old['pi'], row['person']
            pre = raw[pi, sid]
            old_corrections = [x for x in current if x[-1].get('pi') == pi and x[-1].get('student') in [sid] + pre['pre_correction_member'].get('merged', [])]
            assert len(old_corrections) <= 1
            rels = copy.deepcopy(row['relations'])
            chain = fact['identity_source_chain']
            original_text = originals[chain['requested_numeric_profile_url'], chain['profile_sha256']][0]
            raw_links = [tag for tag in re.findall(r'<link\b[^>]*>', original_text, re.I) if (lambda node: node.get('href') == chain['canonical_profile_URI'] and 'canonical' in node.get('rel', []))(BeautifulSoup(tag, 'html.parser').find('link'))]
            assert len(raw_links) == 1
            identity_proof = proof(chain['requested_numeric_profile_url'], chain['profile_sha256'], raw_links[0])
            for membership in old['memberships']:
                s = membership['student']
                assert s['years'] == [2025]
                sources = [proof(s['capture_url'], s['sha256'], s['quote']), identity_proof]
                rels.append(dict(type='researched_membership', role='phd', years=[2025], sources=sources, years_basis='actual_archived_owned_doctoral_observation_bound_to_existing_canonical_person_URI', programme_span_not_asserted=True, degree_conferral_not_asserted=True, identity_basis='numeric_profile_canonical_URI_matches_existing_owned_current_profile_anchor'))
            d = dict(school='epfl', pi=pi, student=sid, action='replace_relations', expected_member_sha256=pre['expected_member_sha256'], relations=rels, roles=list(dict.fromkeys(r.get('role') or 'member' for r in rels)), reason='Exact numeric institutional profile/canonical URI links the reordered raw2025 name to this existing same-PI member. Preserve independently supported2026 and add only the actual archived2025 doctoral observation. No new person, global alias, continuous programme span or conferral inferred.', evidence=[s for r in rels for s in r['sources']])
            corrections.append(dict(case_id=f'{pi}|{sid}|R9-profile-existing-identity-observation', name=row['name'], correction=d, R9_native_member=row, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=old_corrections[0][0] if old_corrections else None, supersedes_existing_correction=old_corrections[0][-1] if old_corrections else None, independently_verified_identity_chain=chain, removed_duplicate_admission_case_id=old['case_id']))
            protected.append(dict(original_unapplied_case_id=old['case_id'], existing_person=sid, existing_name=row['name'], correction_case_id=corrections[-1]['case_id'], independent_source_facts=fact))
            continue
        case = copy.deepcopy(old)
        case['independent_source_facts'] = fact
        for membership in case['memberships']:
            membership['student']['note'] += ' ' + fact['qualification']
            membership['student']['programme_span_not_asserted'] = True
            membership['student']['permanent_EPFL_doctoral_programme_not_asserted'] = True
        refs = fact['individual_profile_metadata_references']
        individual_proofs = []
        for ref in refs:
            individual_proofs.append(proof(ref['url'], ref['sha256'], ref['names_h1'][-1]))
            for role in ref['roles']:
                individual_proofs.append(proof(ref['url'], ref['sha256'], role['literal_role_and_title'].split(' , ')[0]))
        for membership in case['memberships']:
            membership['student'].setdefault('additional_sources', []).extend(copy.deepcopy(individual_proofs))
        if kind == 'source_proven_guest_doctoral_role_qualifier':
            assert old['name'] == 'Anna Peruso'
            for membership in case['memberships']:
                assert membership['student']['years'] == [2026]
                membership['student']['role'] = 'visiting'
                membership['student']['source_role_literal'] += '; individual own-unit Guest PhD Student'
        elif kind == 'dated_parent_doctoral_and_later_current_postdoc_observations_need_temporal_qualification':
            assert old['name'] in {'Jicheng Shi', 'Won Yong Ha'}
            ref = refs[0]
            assert len(ref['roles']) == 1
            quoted_role = ref['roles'][0]['literal_role_and_title'].split(' , ')[0]
            p = proof(ref['url'], ref['sha256'], ref['names_h1'][-1])
            case['memberships'].append(dict(student=dict(name=case['name'], role='postdoc', years=[2026], relationship='membership', lab_scoped_identity=True, **p, additional_sources=[proof(ref['url'], ref['sha256'], quoted_role)], years_basis='actual_later_individual_owned_unit_postdoc_observation_2026_12_20', programme_span_not_asserted=True, degree_conferral_not_asserted=True, note=fact['qualification'])))
            for m in case['memberships'][:-1]:
                m['student']['years_basis'] = 'earlier_dated_parent_doctoral_roster_observation_not_later_current_status'
                m['student']['current_permanent_PhD_at_later_observation_not_asserted'] = True
        cases.append(case)
    assert len(cases) == 45 and len(corrections) == 2 and len(protected) == 3
    groups = {}
    for case in cases:
        groups.setdefault(case['pi'], []).extend(m['student'] for m in case['memberships'])
    assert not validate([dict(pi=pi, students=members) for pi, members in groups.items()], json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text()))
    assert not validate([c['correction'] for c in corrections], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    output = REPORT / 'proposed-r9-owned-profile-memberships.v2.json'
    assert not output.exists()
    result = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_complete_exact_independent_mutation_review', input_bindings=dict(prior_unapplied_part=dict(file=before_path.name, sha256=sha(before_path)), independent_source_facts=dict(file=facts_path.name, sha256=sha(facts_path)), native=R.bindings('epfl')), new_membership_cases=cases, correction_cases=corrections, protected_existing_identities=protected, counts=dict(proposed_new_people=len(cases), observations=sum(len(c['memberships']) for c in cases), existing_member_corrections=len(corrections), duplicate_or_unresolved_expansion_admissions_removed=3), scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=result['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
