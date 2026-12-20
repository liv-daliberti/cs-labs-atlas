"""Prepare complete source-specific V2 role selectors and the BIOSTAT conflict."""
import collections
import copy
import hashlib
import json
import re
import runpy
from pathlib import Path
from urllib.parse import urlsplit

import atlas_paths as P
import evidence_store as E
import student_recall as R
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = REPORT / 'proposed-v2-source-role-repairs.json'
    assert not out.exists(), 'Preserve frozen proposals'
    review_path = REPORT / 'independent-current-person-card-source-facts.v2.json'
    assert sha(review_path) == 'd889732fd5eae04e903c1d7e69cae814be72a2ea2c116883a5a3e18b25a4c38b'
    reviewed = json.loads(review_path.read_text())
    native_path = P.data('students.json', 'epfl')
    native = {(pi, r['person']): r for pi, rows in json.loads(native_path.read_text()).items() for r in rows}
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    preimages = {(r['pi'], r['student']): r for r in json.loads(probe_path.read_text())['members']}
    corr_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    old_corrections = json.loads(corr_path.read_text())
    grouped = collections.defaultdict(list)
    for finding in reviewed['same_source_native_typing_relation_facts']:
        grouped[finding['pi'], finding['native_person']].append(finding)

    def proof(source, quote):
        url = source.get('source_url') or source['url']
        version = H['original'](url, source['sha256'])
        assert version and R.norm_text(quote) in R.page_text(version['raw'])
        return dict(url=url, sha256=source['sha256'], quote=quote)

    def case(key, relations, evidence, reason, holds, facts):
        pi, sid = key
        before, pre = native[key], preimages[key]
        old = [r for r in old_corrections if r.get('school') == 'epfl' and r.get('pi') == pi
               and r['student'] in [sid] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        decision = dict(school='epfl', pi=pi, student=sid, action='replace_relations',
                        expected_member_sha256=pre['expected_member_sha256'], relations=relations,
                        roles=list(dict.fromkeys(r['role'] for r in relations if r.get('role'))),
                        reason=reason, evidence=evidence, source_holds=holds)
        return dict(case_id=f'{pi}|{sid}|v2-source-role', name=before['name'], correction=decision,
                    pre_correction_member=pre['pre_correction_member'], R8_native_member=before,
                    supersedes_existing_correction=old[0] if old else None, source_facts=facts)

    cases = []
    for key, findings in sorted(grouped.items()):
        before = native[key]
        relations = copy.deepcopy(before['relations'])
        holds, evidence, selected = [], [], set()
        for finding in findings:
            i = finding['native_relation_index']
            assert i not in selected
            selected.add(i)
            assert before['relations'][i] == finding['native_relation']
            assert digest(before['relations'][i]) == finding['native_relation_sha256']
            card, source = finding['card'], finding['source']
            role = {'student': 'student', 'visiting': 'visiting', 'visitor': 'visitor',
                    'research_or_technical_staff': 'research_staff'}[card['literal_role_class']]
            p = proof(source, card['quote'])
            evidence.append(p)
            holds.append(dict(original_relation=copy.deepcopy(relations[i]),
                              qualification='Legacy role/span replaced only for this exact bound source. Other years and programme claims are not established by the current card; no absence asserted.'))
            relations[i] = dict(type='researched_membership', role=role, years=[source['year']], sources=[p],
                                source_role_literal=card['literal_job_title'],
                                years_basis='exact_owned_person_local_current_role_card_capture',
                                programme_span_not_asserted=True)
        # A generic current PI-profile PhD heading proves doctoral level, not
        # permanent status, when the same person's explicit current lab title
        # is Guest PhD Student. Earlier and formal degree episodes stay intact.
        guest = [f for f in findings if f['card']['literal_role_class'] == 'visiting']
        nonstudent = [f for f in findings if f['reason'] == 'literal_current_nonstudent_title_competes_with_same_source_PhD_episode']
        for i, rel in enumerate(relations):
            if i in selected or rel.get('role') != 'phd' or len(set(rel.get('years', []))) != 1:
                continue
            year = rel['years'][0]
            if not rel.get('sources') or not all(urlsplit(s['url']).hostname == 'people.epfl.ch' for s in rel['sources']):
                continue
            quotes = ' '.join(s.get('quote', '') for s in rel['sources'])
            if not re.search(r'phd students', quotes, re.I) or re.search(r'past|former|alumni|graduat', quotes, re.I):
                continue
            matching = [f for f in guest + nonstudent if f['source']['year'] == year]
            if not matching:
                continue
            f = matching[0]
            p = proof(f['source'], f['card']['quote'])
            holds.append(dict(original_relation=copy.deepcopy(rel),
                              qualification='Broad current doctoral heading does not independently prove a continuing permanent programme against the exact current visiting/nonstudent title. Preserve the original doctoral statement and degree-level uncertainty.'))
            is_guest_student = f['card']['literal_role_class'] == 'visiting'
            rel.update(type='researched_membership', role='visiting' if is_guest_student else 'member',
                       years_basis='owned_current_doctoral_heading_qualified_by_explicit_person_local_title')
            if not is_guest_student:
                rel['student_period_unproven'] = True
            rel['sources'].append(p)
        dated = []
        for rel in relations:
            if rel.get('years'):
                if rel not in dated:
                    dated.append(rel)
            else:
                holds.append(dict(original_relation=rel, qualification='Positive undated source remains undated; no capture-year episode inferred.'))
        cases.append(case(key, dated, evidence,
                          'Use the complete person-local current job/student title and actual source observation year. Generic students keep role student, explicit Guest PhD episodes use visiting, and current guest/staff cards do not assert PhD programmes. Preserve independent historical student/degree/staff episodes and all source-role uncertainty.',
                          holds, findings))

    # Completed2025 PhD and later2026 administrative doctoral title are
    # competing observations, not proof of a2022–2026 programme interval.
    key = next(k for k, row in native.items() if k[0] == 'Mats Julius Stensrud' and row['name'] == 'Amit Sawant')
    before = native[key]
    graduate = before['relations'][0]
    assert graduate['years'] == [2025, 2025]
    # The legacy native citation77fd... is not an exact recovered body.
    # Use the independently checked actual primary profile in the R8 recall
    # source research instead; keep the older citation in the source holds.
    recall = json.loads((BASE / 'final-recall-r8.root-filled.v2.json').read_text())
    degree_source = next(row['page'] for row in recall['sample'] if row['pi'] == key[0])
    p = proof(degree_source, 'Amit Sawant (2025)')
    heading = proof(degree_source, 'Past EPFL PhD Students')
    relations = [dict(type='researched_membership', role='phd_alumnus', years=[2025], sources=[p, heading],
                      years_basis='printed_owned_past_EPFL_doctoral_year', programme_span_not_asserted=True)]
    observations = []
    for page in reviewed['all176_source_versions_and3231_raw_cards']:
        if page.get('source_owner') != key[0]:
            continue
        for card in page['cards']:
            if card['name'] != 'Amit Sawant':
                continue
            source, year = page['source'], page['source']['year']
            p = proof(source, card['quote'])
            observations.append(dict(source=source, card=card))
            relation = dict(type='researched_membership', role='phd' if year <= 2025 else 'member',
                            years=[year], sources=[p], programme_span_not_asserted=True,
                            years_basis='actual_doctoral_card_capture_before_or_competing_after_printed_degree')
            if year > 2025:
                relation.update(student_period_unproven=True,
                                source_qualification='Positive later group/card observation; continued student programme is unproven after owned degree2025. No2022 start inferred.')
            if relation not in relations:
                relations.append(relation)
    assert any(rel['role'] == 'phd' and rel['years'] == [2025] for rel in relations)
    cases.append(case(key, relations, [s for rel in relations for s in rel['sources']],
                      'Preserve the owned completed-doctoral2025 observation and actual historical doctoral card points. Later2026 Doctoral Assistant cards remain positive group mentions with unproven student period; they do not establish a2022–2026 programme span.',
                      [dict(original_relation=rel, qualification='Original source-role and programme-span claim retained; exact supported source points replace the unproven interval.') for rel in before['relations']], observations))
    assert len(cases) == 25
    schema = json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in cases], schema)
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_final_consolidation_and_exact_independent_review',
                  scientific_inputs_changed=False, native_job=33026033, students_sha256=sha(native_path),
                  preimage_probe_sha256=sha(probe_path), corrections_input_sha256=sha(corr_path),
                  independent_source_facts=dict(file=review_path.name, sha256=sha(review_path)),
                  independent_recall_diagnostic_sha256=sha(REPORT / 'independent-recall-r8-diagnostic-review.json'),
                  cases=cases, same_source_relation_selectors_covered=30,
                  qualification='Source-specific proposal only. Existing correction targets must be consolidated with all remaining source cohorts before one exact independent approval and application. No global forced visiting, programme extension, source-facts-to-approval transfer, native mutation or final audit signoff.')
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), sha256=sha(out), guarded_targets=len(cases))))


if __name__ == '__main__':
    main()
