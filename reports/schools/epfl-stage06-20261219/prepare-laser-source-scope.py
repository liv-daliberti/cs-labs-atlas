"""Freeze person-local LASeR scope repairs, preserving proven EPFL hosting."""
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


def main():
    output = REPORT / 'proposed-laser-source-scope-repairs.json'
    assert not output.exists()
    facts_path = REPORT / 'independent-laser-school-scope-source-facts.json'
    assert sha(facts_path) == '0c4c31236743ec146d231bd17b9272cd77e2c7c0c94aef5e6095be71f4d8b884'
    facts = json.loads(facts_path.read_text())
    native_path = P.data('students.json', 'epfl')
    native = {r['person']: r for r in json.loads(native_path.read_text())['Nate Foster']}
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    pre = {r['student']: r for r in json.loads(probe_path.read_text())['members'] if r['pi'] == 'Nate Foster'}
    corrections_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    corrections = json.loads(corrections_path.read_text())
    own_source = facts['sources']['own_lab_people_receipt']
    own_url = own_source.get('url') or own_source['source_url']
    version = H['original'](own_url, own_source['sha256'])
    assert version
    cases, protected = [], []
    for f in facts['all_nine_member_source_findings']:
        sid, before = f['native_person_id'], f['full_unchanged_native_member']
        assert native[sid] == before
        assert pre[sid] == f['frozen_pre_correction_member_binding']
        card_quote = f['own_lab_person_card']['exact_person_card_quote']
        assert R.norm_text(card_quote) in R.page_text(version['raw'])
        card_proof = dict(url=own_url, sha256=own_source['sha256'], quote=card_quote)
        if before['name'] == 'Thibault Dardinier':
            protected.append(dict(member=before, source_fact=f,
                                  qualification='Explicit own PostdoctoralResearcher(EPFL) and recovered administrative LASER Guest independently support hosting. Preserve the existing postdoc point.'))
            continue
        old = [d for d in corrections if d.get('school') == 'epfl' and d.get('pi') == 'Nate Foster'
               and d['student'] in [sid] + pre[sid]['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        holds = [dict(original_relation=copy.deepcopy(rel), qualification='Retain full source role/adviser/institution provenance; this relation is not by itself proof of an EPFL episode.') for rel in before['relations']]
        d = dict(school='epfl', pi='Nate Foster', student=sid,
                 expected_member_sha256=pre[sid]['expected_member_sha256'],
                 evidence=[card_proof], source_holds=holds, reason=f['source_finding'])
        if f['source_scope_disposition'].startswith('source_scope_hold_'):
            assert not f['independently_recovered_EPFL_institutional_sources']
            d['action'] = 'drop'
            d['source_holds'].append(dict(source=card_proof, observation_year=2026,
                                           qualification='Positive Cornell/group role retained; only active EPFL attribution held pending positive host proof. No universal absence, nonmembership or visiting subtype inferred.'))
        else:
            assert before['name'] in {'Aditya Senthilnathan', 'Mark Louis Barbone'}
            expected = 'de3427e03f4c46d251445afd338e9df04fa8843f119561114c6267a8dee8a6cf' if before['name'] == 'Aditya Senthilnathan' else 'bccb610f3090cf627665533ec5e44dc7062385279ade00f44204224d30d90d75'
            institutional = next(x for x in f['independently_recovered_EPFL_institutional_sources']
                                 if x['source_receipt']['metadata']['sha256'] == expected)
            receipt = institutional['source_receipt']
            raw_path = Path(receipt['exact_raw_copy'])
            assert sha(raw_path) == expected and receipt['metadata']['status'] == 200
            text = R.page_text(raw_path.read_bytes())
            proofs = []
            for quote in ['Student , Doctoral program in computer and communication sciences',
                          'External Student , Networked Systems Abstractions Lab', before['name']]:
                assert R.norm_text(quote) in text
                proofs.append(dict(url=receipt['metadata']['url'], sha256=expected, quote=quote))
            # The PI-owned student listing supplies the adviser statement;
            # the institutional profile independently supplies this school's
            # programme registration and LASER hosting. Neither claims a
            # unique degree-granting institution or permanent/visiting subtype.
            own_pi_rel = next(copy.deepcopy(rel) for rel in before['relations']
                              if any(s['url'] == 'https://natefoster.org/students/' for s in rel['sources']))
            own_pi_rel.update(years=[2026], programme_span_not_asserted=True,
                              years_basis='owned_current_student_listing_with_independently_verified_EPFL_LASER_host_point')
            own_pi_rel['sources'].extend(proofs)
            rel = dict(type='researched_membership', role='phd', years=[2026], sources=proofs,
                       programme_span_not_asserted=True, degree_conferral_not_asserted=True,
                       years_basis='actual_institutional_EDIC_student_registration_and_LASER_external_student_host_point',
                       source_qualification='Doctoral programme registration and external lab hosting are explicit. Degree grantor, permanent/visiting subtype and programme start/end are not inferred.')
            d.update(action='replace_relations', roles=['phd'], relations=[own_pi_rel, rel])
            d['evidence'].extend(proofs)
        cases.append(dict(case_id=f'Nate Foster|{sid}|LASER-school-scope', name=before['name'], correction=d,
                          pre_correction_member=pre[sid]['pre_correction_member'], R8_native_member=before,
                          supersedes_existing_correction=old[0] if old else None, source_facts=f))
    assert len(cases) == 8 and len(protected) == 1
    assert sum(c['correction']['action'] == 'drop' for c in cases) == 6
    assert not validate([c['correction'] for c in cases], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    result = dict(school='epfl', author='codex-epfl-stage06-20261219', status='pending_exact_independent_consolidated_review',
                  scientific_inputs_changed=False, native_job=33026033, students_sha256=sha(native_path),
                  preimage_probe_sha256=sha(probe_path), corrections_input_sha256=sha(corrections_path),
                  source_facts=dict(file=facts_path.name, sha256=sha(facts_path)), cases=cases, protected_cases=protected,
                  qualification='All nine existing LASeR members considered individually. Verified institutional hosting survives Cornell labels. The other six source-scoped claims remain positive provenance holds, not absence. New RS3LAB individual-PI assignment remains held under the unresolved multiple-leader context. No scientific mutation or Stage6 signoff.')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), cases=len(cases), scope_holds=6, positive_EPFL_episodes_preserved=3)))


if __name__ == '__main__':
    main()
