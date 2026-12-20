"""Prepare guarded person-local role/date repairs from the signed plain audit."""
import copy
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    fact_path = REPORT / 'independent-r9-dlab-aimm-csft-source-facts.json'
    assert sha(fact_path) == 'd64b54d081d0d5a01057bb1f5ed5de6f162742d6c17471d627d4ba0028158f31'
    facts = json.loads(fact_path.read_text())
    texts = {}
    for receipt in facts['source_receipts']:
        raw = Path(receipt['raw_path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == receipt['sha256']
        texts[receipt['url'], receipt['sha256']] = R.page_text(raw)
    raw = {(r['pi'], r['student']): r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']}
    native = {(pi, r['person']): r for pi, rows in R._students('epfl').items() for r in rows}
    active = list(E.find('epfl', 'student-corrections.json'))
    cases, held = [], []

    def proof(p):
        assert R.norm_text(p['quote']) in texts[p['url'], p['sha256']], p
        return {k: p[k] for k in ('url', 'sha256', 'quote')}

    def episode(obs):
        years = obs.get('source_safe_membership_point_years', obs.get('source_safe_membership_years_or_printed_interval'))
        assert years
        return dict(type='researched_membership', role=obs['canonical_role_lead'], years=years, sources=[proof(obs[k]) for k in ('source', 'role_heading_source', 'time_or_section_source')], source_role_literal=obs['literal_role_or_heading'], source_time_literal=obs['section'], years_basis='source_printed_person_local_episode_or_actual_current_original_point', programme_span_not_asserted=obs.get('endpoint_is_not_conferral_or_start', obs.get('current_source_point_not_programme_span', False)), degree_conferral_not_asserted=True)

    for f in facts['source_findings']:
        number = int(f['finding_id'].rsplit('-', 1)[-1])
        if number not in {1, 2, 3, 5, 6, 7, 8}:
            held.append(f)
            continue
        key = f['pi'], f['person']
        row = native[key]
        assert row == f['native_full_row']
        pre = raw[key]
        old = [x for x in active if x[-1].get('pi') == key[0] and x[-1].get('student') in [key[1]] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        before = row['relations']
        if number == 7:
            removed = [r for r in before if r.get('role') == 'phd' and r.get('years') == [2017, 2022]]
        elif number == 8:
            removed = [r for r in before if r.get('role') == 'postdoc' and r.get('years') == [2016, 2022]]
        else:
            assert len(before) == 1
            removed = before
        assert removed
        relations = [copy.deepcopy(r) for r in before if r not in removed]
        seen = set()
        for obs in f['source_observations']:
            role = obs['canonical_role_lead']
            years = obs.get('source_safe_membership_point_years', obs.get('source_safe_membership_years_or_printed_interval'))
            if not years or role not in {'phd', 'masters', 'intern', 'student', 'postdoc'}:
                continue
            if number == 7 and (role, years) != ('masters', [2017]):
                continue
            if number == 8:
                continue  # Correct independently sourced2021–22 relation survives.
            marker = role, tuple(years)
            if marker not in seen:
                relations.append(episode(obs))
                seen.add(marker)
        assert relations
        decision = dict(school='epfl', pi=key[0], student=key[1], action='replace_relations', expected_member_sha256=pre['expected_member_sha256'], relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)), reason=f['facts'] + ' Preserve source-positive lab episodes and literal roles without conferral, programme transition or personal-adviser inference.', evidence=[s for r in relations for s in r['sources']], source_holds=[dict(held_relation=r, reason='Superseded interpretation; frozen full original and independent source findings remain provenance.') for r in removed])
        if number == 8:
            decision['source_holds'].extend(dict(source_observation=o, reason='Separate external exchange context does not date local postdoc.') for o in f['source_observations'] if o['canonical_role_lead'] == 'external_or_other_PI_exchange_association_only')
        cases.append(dict(case_id=f'{key[0]}|{key[1]}|R9-plain-role-date', name=row['name'], correction=decision, R9_native_member=row, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=old[0][0] if old else None, supersedes_existing_correction=old[0][-1] if old else None, source_finding_ids=[f['finding_id']]))
    schema = json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in cases], schema)
    output = REPORT / 'proposed-r9-plain-roster-corrections.v1.json'
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_exhaustive_exact_independent_review_not_approved', input_bindings=dict(independent_source_facts=dict(path=str(fact_path), sha256=sha(fact_path)), native=R.bindings('epfl')), correction_cases=cases, qualified_uncompiled_findings=held, scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(corrections=len(cases), uncompiled_findings=len(held), sha256=sha(output))))


if __name__ == '__main__':
    main()
