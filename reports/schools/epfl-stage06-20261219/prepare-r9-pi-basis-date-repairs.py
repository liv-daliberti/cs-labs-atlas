"""Prepare exact source-issued doctoral events without capture-year projection."""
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
    output = REPORT / 'proposed-r9-pi-basis-date-repairs.v1.json'
    assert not output.exists(), 'Preserve all frozen proposals'
    fact_path = BASE / 'pi-basis-student-date-source-facts.r9.v3.json'
    assert sha(fact_path) == '048a60a57c2849c79f59ec595c4fc4410b229ffc14030a8c006125368ab3117d'
    facts = json.loads(fact_path.read_text())
    assert facts['binds'] == R.bindings('epfl')
    inv_path = BASE / 'pi-basis-student-date-class.r9.json'
    inventory = json.loads(inv_path.read_text())
    original = {(r['pi'], r['student']): r for r in inventory['cases']}
    native = {(pi, row['person']): row for pi, rows in R._students('epfl').items() for row in rows}
    probe_path = BASE / 'all-member-preimages-r9-repair-inputs.json'
    raw = {(r['pi'], r['student']): r for r in json.loads(probe_path.read_text())['members']}
    current = list(E.find('epfl', 'student-corrections.json'))
    thesis_path = P.data('thesis-evidence.json', 'epfl')
    thesis_rows = json.loads(thesis_path.read_text())
    cases = []
    protected = []
    for finding in facts['cases']:
        key = finding['pi'], finding['student']
        found = finding['matched_metadata']
        assert len(found) == 1, key
        item = found[0]
        assert len(item['issue_years']) == 1
        year = item['issue_years'][0]
        assert 2016 <= year <= 2026
        types = [r['value'] for r in item['bibliographic_metadata'].get('dc.type', [])]
        assert types == ['thesis::doctoral thesis'], (key, types)
        before = native[key]
        assert before == original[key]['R9_native_member']
        if finding['native_basis_years'] == [year]:
            protected.append(dict(pi=key[0], student=key[1], name=finding['name'], source_issue_year=year, disposition='Existing2026 year supported; retain without claiming programme start or conferral.'))
            continue
        old_rel = original[key]['pi_basis_relation']
        relations = [copy.deepcopy(r) for r in before['relations'] if r != old_rel]
        holds = [dict(held_relation=old_rel, why='PI-basis record capture/observation year does not date the doctoral relationship; exact original item supplies an earlier issue event. Not a claim that no other2026 role could exist.')]
        # This prior input explicitly combined an earlier masters and later
        # doctoral thesis into one apparent PhD interval. Keep the unsourced
        # masters lead qualified until its own original record is recovered.
        if finding['name'] == 'Niccolò Discacciati':
            combined = [r for r in relations if r.get('years') == [2018, 2023] and r.get('sources') == old_rel['sources']]
            assert len(combined) == 1
            relations.remove(combined[0])
            mentions = [s for group in thesis_rows for s in group.get('students', []) if s.get('name') == finding['name']]
            assert len(mentions) == 1 and '(2018, masters)' in mentions[0]['note']
            holds.append(dict(held_relation=combined[0], prior_reviewed_input=mentions[0], why='The existing input note distinguishes masters2018 item154152 and doctoral2023 item200742. The2023 doctoral source cannot prove doctoral study starting2018. Preserve the earlier masters lead without asserting an original not yet recovered, degree absence or a programme interval.'))
        source = item['source']
        proofs = []
        for field in ('dc.contributor.author', 'dc.contributor.advisor', 'dc.date.issued', 'dc.type'):
            quotes = item['exact_field_quotes'][field]
            assert quotes
            proofs.append(dict(url=source['source_url'], sha256=source['sha256'], quote=quotes[0]))
        new = dict(type='thesis_adviser', role='phd', years=[year], sources=proofs, source_record_id=item['source_record_id'], bibliographic_metadata_sha256=item['metadata_sha256'], years_basis='explicit_institutional_doctoral_thesis_issue_event', degree_conferral_not_asserted=True, programme_span_not_asserted=True)
        relations.append(new)
        old = [row for row in current if row[-1].get('pi') == key[0] and row[-1].get('student') in [key[1]] + raw[key]['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1, key
        decision = dict(school='epfl', pi=key[0], student=key[1], action='replace_relations', expected_member_sha256=raw[key]['expected_member_sha256'], relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)), reason='Source-issued doctoral thesis event replaces the unsupported capture-year PI-basis student point. Every independently supported other role/episode is retained; issue year is not degree conferral, programme start/end or proof of absence in another year.', evidence=proofs, source_holds=holds)
        cases.append(dict(case_id=f'{key[0]}|{key[1]}|R9-pi-basis-date', name=finding['name'], correction=decision, R9_native_member=before, pre_correction_member=raw[key]['pre_correction_member'], supersedes_evidence_id=old[0][0] if old else None, supersedes_existing_correction=old[0][-1] if old else None, metadata_source_facts=finding))
    assert len(cases) == 31 and len(protected) == 19
    schema = json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in cases], schema)
    result = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_exhaustive_independent_exact_review_not_approved', input_bindings=dict(source_facts=dict(path=str(fact_path), sha256=sha(fact_path)), native_students=dict(path=str(P.data('students.json', 'epfl')), sha256=sha(P.data('students.json', 'epfl'))), preimage_probe=dict(path=str(probe_path), sha256=sha(probe_path)), thesis_evidence=dict(path=str(thesis_path), sha256=sha(thesis_path))), correction_cases=cases, supported_unchanged_class_cases=protected, scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(corrections=len(cases), protected=len(protected), sha256=sha(output))))


if __name__ == '__main__':
    main()
