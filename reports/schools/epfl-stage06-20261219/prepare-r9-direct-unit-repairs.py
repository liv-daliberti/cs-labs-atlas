"""Reconcile complete direct-unit source class with actual scoped role/date slots."""
import collections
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


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def unique(values):
    result = []
    for value in values:
        if value not in result:
            result.append(copy.deepcopy(value))
    return result


def main():
    facts_path = REPORT / 'independent-r9-direct-unit-and-profile-source-facts.json'
    assert sha(facts_path) == '354707b06b93109191f292231025a424fc1a347f90095bf69307d6b5d2b48be2'
    facts = json.loads(facts_path.read_text())
    assert {k: v['sha256'] for k, v in facts['native_bindings'].items()} == R.bindings('epfl')
    originals = {}
    for receipt in facts['original_source_receipts']:
        raw = Path(receipt['raw_path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == receipt['sha256']
        originals[receipt['url'], receipt['sha256']] = dict(raw=R.norm_text(raw.decode('utf-8', errors='replace')), visible=R.page_text(raw), receipt=receipt)

    def proof(p):
        original = originals[p['url'], p['sha256']]
        assert R.norm_text(p['quote']) in original['raw'] or R.norm_text(p['quote']) in original['visible'], p
        return {k: p[k] for k in ('url', 'sha256', 'quote')}

    def extra(f, quote):
        return proof(dict(url=f['source_url'], sha256=f['source_sha256'], quote=quote))

    def source_year(f):
        match = re.search(r'/web/(\d{4})\d{4,10}', f['source_url'])
        if match:
            return int(match[1])
        receipt = originals[f['source_url'], f['source_sha256']]['receipt']['receipt']
        year = receipt.get('year')
        if year is None:
            stamp = receipt.get('fetched_at') or receipt.get('observed')
            assert stamp and str(stamp)[:4].isdigit()
            year = int(str(stamp)[:4])
        return int(year)

    native = {(r['pi'], r['person']): r['native_full_row'] for r in facts['complete_current_native_member_rows']}
    preimages = {(r['pi'], r['student']): r for r in json.loads((BASE / 'all-member-preimages-r9-repair-inputs.json').read_text())['members']}
    by_target = collections.defaultdict(list)
    for f in facts['direct_unit_relation_source_facts']:
        key = f['pi'], f['person']
        assert digest(native[key]) == f['native_member_sha256']
        assert native[key]['relations'][f['relation_index']] == f['exact_R9_relation']
        by_target[key].append(f)
    active = list(E.find('epfl', 'student-corrections.json'))
    cases, held_targets = [], []
    for key, findings in sorted(by_target.items()):
        row = native[key]
        if not any(f['recovered_original'] for f in findings):
            held_targets.append(dict(pi=key[0], person=key[1], name=row['name'], R9_native_member=row, source_facts=findings, qualification='Original unavailable; leave existing source claim unchanged and explicitly unverified. No absence, source recovery or role certainty is inferred. This is not approval of the original claim.'))
            continue
        remove = [f['exact_R9_relation'] for f in findings]
        class_keys = {(f['source_url'], f['source_sha256']) for f in findings}
        if row['name'] == 'Michael Köpf':
            class_keys.add(('https://web.archive.org/web/20250622000454id_/https://www.epfl.ch/labs/dias/people/', '518c8bfed456b14096fe5c4afd2816bd22e7aba5728c3af115e4e829336ddf28'))
        relations, holds = [], []
        for rel in row['relations']:
            if rel in remove:
                holds.append(dict(previous_relation=rel, reason='Source-class interpretation superseded by actual scoped metadata/card facts; full original remains lineage.'))
            elif rel.get('type') != 'thesis_adviser' and rel.get('sources') and all((s['url'], s['sha256']) in class_keys for s in rel['sources']):
                holds.append(dict(previous_relation=rel, reason='Same source family interpreted through an additional ingestion route; replace consistently, preserving independently sourced other episodes.'))
            else:
                relations.append(copy.deepcopy(rel))
        new_relations, evidence = [], []
        for f in findings:
            kind = f['verdict']
            if not f['recovered_original']:
                holds.append(dict(source_facts=f, reason='Exact original not recovered; replaced active class interpretation only because separately recovered positive facts for this same existing record survive. No negative history inference.'))
                continue
            metadata_proofs = unique([proof(p) for item in f['matching_institutional_person_metadata'] for p in item['literal_selected_field_sources']])
            html_proofs = unique([proof(p) for c in f.get('literal_HTML_person_contexts', []) for p in c['sources']])
            evidence.extend(metadata_proofs + html_proofs)
            if kind in {'shared_IPG_person_to_Telatar_scope_hold', 'positive_RS3_unit_project_student_PI_attribution_hold'}:
                holds.append(dict(positive_unit_or_programme_source_facts=f, research_host_assignment_unproven=True, no_absence_inference=True, reason='Actual unit/programme association remains positive. Shared source/group membership does not establish this individual PI research-lab tie. Specific native PI lab identity is retained.'))
                continue
            if f['source_safe_dated_episodes']:
                for episode in f['source_safe_dated_episodes']:
                    assert episode['start_date_is_real_calendar_date']
                    first = int(episode['unit_role_startDate'][:4])
                    years = [first]
                    if episode['end_date_is_real_calendar_date']:
                        last = int(episode['unit_role_endDate'][:4])
                        assert first <= last <= 2026
                        if first != last:
                            years.append(last)
                    assert 2016 <= first <= 2026
                    assert metadata_proofs
                    new_relations.append(dict(type='researched_membership', role=episode['canonical_role_lead'], years=years, sources=metadata_proofs, source_person_record_ids=[m['JSON_person_id'] for m in f['matching_institutional_person_metadata']], source_unit=episode['unit'], source_unit_authority=episode['unit_authority'], source_metadata_group_position=episode['metadata_group_position'], source_role_literal=episode['literal_role'], source_unit_role_start_date=episode['unit_role_startDate'], source_unit_role_end_date=episode['unit_role_endDate'], years_basis='explicit_person_local_unit_role_appointment_dates_not_programme_dates', programme_span_not_asserted=True, degree_conferral_not_asserted=True, unknown_placeholder_end_not_currentness_proof=not episode['end_date_is_real_calendar_date']))
                continue
            assert kind in {'literal_HTML_role_time_scope_review', 'mixed_students_scholars_degree_and_status_qualification'}, kind
            if f['name'] == 'Hayden Richard Stec' and not html_proofs:
                sources = [extra(f, 'Hayden Richard Stec'), extra(f, 'Doctoral Assistant'), extra(f, 'Fellowship Program in Computer and Communication Sciences')]
                corroborated = [r for r in new_relations if r['role'] == 'phd' and r['years'] == [2026]]
                assert corroborated
                corroborated[0]['sources'].extend(sources)
                evidence.extend(sources)
                holds.append(dict(source_facts=f, reason='Individual EDIC fellowship role corroborates doctoral status; the independent owned ML4ED2026 roster establishes lab scope. Programme role alone is not personal PI hosting.'))
                continue
            if f['class_index'] == 76:
                # Alumni is in a different table cell. Flattened reading must
                # not turn the separate current doctoral column into alumni.
                original = originals[f['source_url'], f['source_sha256']]['receipt']
                soup = BeautifulSoup(Path(original['raw_path']).read_bytes(), 'html.parser')
                anchor = soup.find('a', href='http://people.epfl.ch/sam.whitlock')
                assert anchor and anchor.get_text(' ', strip=True) == 'Sam Whitlock'
                cell = anchor.find_parent('td')
                assert cell and anchor.find_previous('h3').get_text(' ', strip=True) == 'PhD students'
                assert not any(h.get_text(' ', strip=True) == 'Alumni' for h in cell.find_all(['h2', 'h3', 'h4']))
                sources = [extra(f, 'Sam Whitlock'), extra(f, 'PhD students'), extra(f, 'Data Center Systems Lab')]
                role, years = 'phd', [source_year(f)]
            else:
                assert html_proofs, f['class_index']
                sources = html_proofs
                years = [source_year(f)]
                if kind == 'mixed_students_scholars_degree_and_status_qualification':
                    heading = 'Master students/Research Scholars' if years == [2024] else 'Bachelor-Master students/Research Scholars'
                    sources += [extra(f, heading)]
                    role = 'member'
                elif f['class_index'] == 0 or f['name'] == 'Hayden Richard Stec':
                    role = 'phd'
                else:
                    assert key[0] == 'Anastasia Ailamaki' and years == [2026]
                    role = 'masters'
                    sources += [extra(f, 'Master students')]
            evidence.extend(sources)
            rel = dict(type='researched_membership', role=role, years=years, sources=unique(sources), years_basis='actual_archive_or_live_current_roster_observation' if years else 'positive_owned_doctoral_roster_association_date_unresolved', programme_span_not_asserted=True, degree_conferral_not_asserted=True)
            if role == 'member':
                rel.update(student_status_unresolved=True, source_role_literal=heading, narrow_degree_status_not_asserted=True)
            new_relations.append(rel)
        if row['name'] == 'Michael Köpf':
            url = 'https://web.archive.org/web/20250622000454id_/https://www.epfl.ch/labs/dias/people/'
            body_sha = '518c8bfed456b14096fe5c4afd2816bd22e7aba5728c3af115e4e829336ddf28'
            sources = [proof(dict(url=url, sha256=body_sha, quote=q)) for q in ['Michael Köpf Student/Auxiliary', 'Bachelor-Master students/Research Scholars']]
            new_relations.append(dict(type='researched_membership', role='student', years=[2025], sources=sources, source_role_literal='Student/Auxiliary', years_basis='actual_archived_person_local_student_card', narrow_degree_status_not_asserted=True, programme_span_not_asserted=True, degree_conferral_not_asserted=True))
            evidence.extend(sources)
        relations = unique(relations + new_relations)
        evidence = unique(evidence + [s for rel in relations for s in rel['sources']])
        assert evidence, row['name']
        pre = preimages[key]
        existing = [x for x in active if x[-1].get('pi') == key[0] and x[-1].get('student') in [key[1]] + pre['pre_correction_member'].get('merged', [])]
        assert len(existing) <= 1
        d = dict(school='epfl', pi=key[0], student=key[1], action='replace_relations' if relations else 'drop', expected_member_sha256=pre['expected_member_sha256'], reason='Complete direct-unit source-class reconciliation. Preserve actual per-person/per-unit role/date slots, separately dated roster observations and every independently supported other episode. Employment dates are not doctoral programme spans/conferral. Shared group source claims and unavailable originals remain positive held provenance; no absence, forced personal adviser, global role transfer, degree-home or campus-presence inference.', evidence=evidence, source_holds=holds)
        if relations:
            d.update(relations=relations, roles=list(dict.fromkeys(r.get('role') or 'member' for r in relations)))
        cases.append(dict(case_id=f'{key[0]}|{key[1]}|R9-complete-direct-unit', name=row['name'], correction=d, R9_native_member=row, pre_correction_member=pre['pre_correction_member'], expected_member_sha256=pre['expected_member_sha256'], supersedes_evidence_id=existing[0][0] if existing else None, supersedes_existing_correction=existing[0][-1] if existing else None, independent_source_class_indices=[f['class_index'] for f in findings]))
    assert len(by_target) == 73 and len(held_targets) == 1 and held_targets[0]['name'] == 'Stefan Taga'
    errors = validate([c['correction'] for c in cases], json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    assert not errors, errors[:20]
    output = REPORT / 'proposed-r9-complete-direct-unit-repairs.v1.json'
    assert not output.exists()
    all_native = R._students('epfl')
    carlo = next(r for r in all_native['Anastasia Ailamaki'] if r['name'] == 'Carlo Musso')
    assert any(r.get('role') == 'masters' and r['years'] == [2025, 2025] and any(s['sha256'].startswith('1df7557e') for s in r['sources']) for r in carlo['relations'])
    payload = dict(school='epfl', author='codex-epfl-stage06-20261219', status='frozen_pending_exhaustive_exact_independent_source_role_scope_and_guard_review', input_bindings=dict(independent_source_facts=dict(file=facts_path.name, sha256=sha(facts_path)), native=R.bindings('epfl')), correction_cases=cases, qualified_unchanged_source_claim_holds=held_targets, complete_mixed_DIAS_scope_qualification=dict(own_2024_named_cards=3, own_2025_named_cards=6, all_window_observations=9, direct_class_observations=7, additional_Michael_2025_student_not_undergraduate_corrected=True, additional_Carlo_2025_StudentAux_source_qualified_with_existing_independent_masters_2025_event_preserved=carlo), counts=dict(source_class_relations=96, PI_member_pairs=73, proposed_guarded_member_repairs=len(cases), proposed_complete_row_drops=sum(c['correction']['action'] == 'drop' for c in cases), unverified_unchanged_member_holds=len(held_targets)), scientific_inputs_changed=False, native_changed=False)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(counts=payload['counts'], sha256=sha(output))))


if __name__ == '__main__':
    main()
