"""Preserve the remaining independently read existing-member roster episodes."""
import collections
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


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    facts_path = REPORT / 'independent-r10-preconsolidation-identity-and-existing-episodes.json'
    assert sha(facts_path) == '7506bc8a83bdf651efc904b498e699a470b8c5d9a1781749d1cd5718a48c348b'
    facts = json.loads(facts_path.read_text())
    originals = {}
    for receipt in facts['source_receipts']:
        raw = Path(receipt['raw_path']).read_bytes()
        s = receipt['source']
        assert hashlib.sha256(raw).hexdigest() == s['sha256']
        originals[s.get('url') or s['source_url'], s['sha256']] = R.page_text(raw)

    def proof(p):
        assert R.norm_text(p['quote']) in originals[p['url'], p['sha256']], p
        return {k: p[k] for k in ('url', 'sha256', 'quote')}

    native = {(pi, r['person']): r for pi, rows in R._students('epfl').items() for r in rows}
    raw = {(r['pi'], r['student']): r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']}
    additions = collections.defaultdict(list)
    holds = []
    for f in facts['DISAL_protected_existing_episode_source_facts']:
        if not f['recommended_factual_handling'].startswith('append_source_bound'):
            holds.append(f)
            continue
        key = f['pi'], f['native_person']
        assert f['full_native_row'] == native[key] and digest(native[key]) == f['full_native_row_sha256']
        o = f['source_observation']
        sources = [proof(o['source'])]
        sources.extend(proof(dict(url=o['source']['url'], sha256=o['source']['sha256'], quote=q)) for q in [o['source_heading'], o['source_academic_year']])
        relation = dict(type='researched_membership', role=o['role'], years=o['years'], sources=sources, source_role_literal=o['source_heading'], source_academic_year=o['source_academic_year'], years_basis='literal_source_academic_year_student_cohort', programme_span_not_asserted=True, degree_conferral_not_asserted=True, exact_calendar_semester_not_asserted=True)
        additions[key].append(dict(relation=relation, independently_reviewed_source_fact=f))
    for f in facts['DLAB_gap_observations']:
        if f['identity_disposition'] != 'exact_normalized_native_or_existing_alias':
            holds.append(f)
            continue
        selector, obs = f['native_selector'], f['source_fact']
        key = selector['pi'], selector['person']
        assert selector['full_native_row'] == native[key] and digest(native[key]) == selector['full_native_row_sha256']
        relation = dict(type='researched_membership', role=obs['canonical_role_lead'], years=obs['source_safe_membership_point_years'], sources=[proof(obs[k]) for k in ('source', 'role_heading_source', 'time_or_section_source')], source_role_literal=obs['literal_role_or_heading'], source_time_literal=obs['section'], years_basis='source_printed_person_local_episode_or_actual_current_original_point', programme_span_not_asserted=obs.get('endpoint_is_not_conferral_or_start', obs.get('current_source_point_not_programme_span', False)), degree_conferral_not_asserted=True)
        additions[key].append(dict(relation=relation, independently_reviewed_source_fact=f))
    active = list(E.find('epfl', 'student-corrections.json'))
    cases = []
    for key, episodes in sorted(additions.items()):
        row, pre = native[key], raw[key]
        old = [x for x in active if x[-1].get('pi') == key[0] and x[-1].get('student') in [key[1]] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        relations = copy.deepcopy(row['relations'])
        for episode in episodes:
            if episode['relation'] not in relations:
                relations.append(episode['relation'])
        d = dict(school='epfl', pi=key[0], student=key[1], action='replace_relations', expected_member_sha256=pre['expected_member_sha256'], relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)), reason='Preserve every independently supported current or later doctoral/staff/other episode and attach the complete original earlier masters, project or internship observations to this existing same-PI record. Explicit role periods, until-year observations and academic cohorts remain distinct from degree grants, personal programme spans and current permanent PhD claims. The six explicit identity-conditional attachments remain held as positive source facts, not denied episodes or guessed aliases.', evidence=[s for e in episodes for s in e['relation']['sources']])
        cases.append(dict(case_id=f'{key[0]}|{key[1]}|R10-existing-DISAL-DLAB-episodes', name=row['name'], correction=d, R9_native_member=row, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=old[0][0] if old else None, supersedes_existing_correction=old[0][-1] if old else None, independently_reviewed_episode_facts=episodes))
    assert len(cases) == 32 and sum(len(v) for v in additions.values()) == 34 and len(holds) == 6
    errors = validate([c['correction'] for c in cases], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    assert not errors, errors[:10]
    output = REPORT / 'proposed-r10-disal-dlab-existing-episodes.v1.json'
    assert not output.exists()
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_consolidation_actual_gather_and_exhaustive_exact_independent_review', input_bindings=dict(independent_source_facts=dict(file=facts_path.name, sha256=sha(facts_path)), native=R.bindings('epfl')), correction_cases=cases, positive_source_identity_attachment_holds=holds, counts=dict(existing_member_repairs=len(cases), added_episode_observations=34, identity_conditional_positive_observations_held=6), scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
