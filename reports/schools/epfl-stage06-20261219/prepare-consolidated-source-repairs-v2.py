"""Revise the rejected frozen batch without mutating its history or inputs."""
import argparse
import collections
import copy
import hashlib
import json
import runpy
from pathlib import Path
from types import SimpleNamespace

from bs4 import BeautifulSoup

import atlas_paths as P
import evidence_store as E
import student_recall as R
from pihier import students as S
from schema_check import validate

BASE = P.SCRATCH / 'epfl-stage06-20261219'
REPORT = Path(__file__).resolve().parent
H = runpy.run_path(str(BASE / 'recall_evidence.py'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rejection', required=True)
    args = parser.parse_args()
    before_path = REPORT / 'proposed-r8-consolidated-scientific-repairs.json'
    output = REPORT / 'proposed-r8-consolidated-scientific-repairs.v2.json'
    assert not output.exists()
    assert sha(before_path) == '97abb661da6da2e0e09360559477cb04b762bd1bdb64d9ad7971939116c4fe33'
    rejection_path = REPORT / args.rejection
    assert rejection_path.resolve().parent == REPORT
    rejection = json.loads(rejection_path.read_text())
    before = json.loads(before_path.read_text())
    assert rejection['proposal_sha256'] == sha(before_path) and rejection['reviewer'] != before['author']
    assert rejection['decision'].startswith('reject')
    for binding in before['input_bindings'].values():
        assert sha(Path(binding['path'])) == binding['sha256']
    result = copy.deepcopy(before)
    native = {(pi, r['person']): r for pi, rows in json.loads(Path(before['input_bindings']['students']['path']).read_text()).items() for r in rows}
    raw = {(r['pi'], r['student']): r for r in json.loads(Path(before['input_bindings']['preimage_probe']['path']).read_text())['members']}
    store_rows = list(E.find('epfl', 'student-corrections.json'))
    corrections = {(c['correction']['pi'], c['correction']['student']): c for c in result['correction_cases']}
    removed = [c for c in result['new_membership_cases'] if c['name'] in {'Aryo Lotfi', 'Anna Auria', 'Jorge Andres Medina Moreira'}]
    assert len(removed) == 3
    result['new_membership_cases'] = [c for c in result['new_membership_cases'] if c not in removed]
    protections, changed = [], []

    def proof(url, raw_sha, quote):
        version = H['original'](url, raw_sha)
        assert version and R.norm_text(quote) in R.page_text(version['raw']), (url, raw_sha, quote)
        return dict(url=url, sha256=raw_sha, quote=quote)

    def add_to_existing(pi, name, episode, identity_facts):
        matched = [(k, r) for k, r in native.items() if k[0] == pi and r['name'] == name]
        assert len(matched) == 1
        key, row = matched[0]
        assert key not in corrections
        pre = raw[key]
        old = [r for r in store_rows if r[-1].get('pi') == pi and r[-1].get('student') in [key[1]] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        rels = copy.deepcopy(row['relations']) + [episode]
        d = dict(school='epfl', pi=pi, student=key[1], action='replace_relations',
                 expected_member_sha256=pre['expected_member_sha256'], relations=rels,
                 roles=list(dict.fromkeys(r['role'] for r in rels if r.get('role'))),
                 reason='Preserve every existing episode and attach the independently source-bound alternate-name observation to this existing member. No second person, name-only join, new global alias or continuous programme interval.',
                 evidence=episode['sources'])
        c = dict(case_id=f'{pi}|{key[1]}|consolidated-correction', name=name, correction=d,
                 pre_correction_member=pre['pre_correction_member'], R8_native_member=row,
                 supersedes_existing_correction=old[0][-1] if old else None,
                 supersedes_evidence_id=old[0][0] if old else None,
                 independently_reviewed_identity_facts=identity_facts,
                 proposal_provenance=dict(file=rejection_path.name, sha256=sha(rejection_path)))
        corrections[key] = c
        return c

    for case in removed:
        pi, short = case['pi'], case['name']
        if short == 'Jorge Andres Medina Moreira':
            full, uri = 'Jorge Medina', 'https://people.epfl.ch/jorge.medinamoreira?lang=en'
            sources = []
            for url, raw_sha, label in [
                ('https://web.archive.org/web/20250322053319id_/https://www.epfl.ch/labs/spoc/members/', 'a522cf181ca3de64e4e5f29b45a442f5434ecbd2b04aae493398402c5b65fb0d', 'Jorge Andres Medina Moreira'),
                ('https://www.epfl.ch/labs/spoc/members/', '1476fb7f34ab30916b544912dd03f4f336a426318fb876da23012f1fa0d1c4f8', 'Jorge Medina Moreira'),
            ]:
                v = H['original'](url, raw_sha)
                assert v
                anchors = [a for a in BeautifulSoup(v['raw'].decode('utf-8'), 'html.parser').find_all('a', href=uri) if a.get_text(' ', strip=True) == label]
                assert len(anchors) == 1
                sources.append(dict(url=url, sha256=raw_sha, name=label, person_href=uri))
            p = proof(sources[0]['url'], sources[0]['sha256'], 'Jorge Andres Medina Moreira Project Student')
            episode = dict(type='researched_membership', role='student', years=[2025], sources=[p],
                           years_basis='actual_archived_project_student_card_with_exact_same_institutional_person_URI',
                           programme_span_not_asserted=True, degree_conferral_not_asserted=True)
            c = add_to_existing(pi, full, episode, sources)
        elif short == 'Anna Auria':
            full, doi = 'Anna Auría Rasclosa', '10.5075/epfl-thesis-7617'
            student = case['memberships'][0]['student']
            v = H['original'](student['url'], student['sha256'])
            assert v
            anchors = [a for a in BeautifulSoup(v['raw'].decode('utf-8'), 'html.parser').find_all('a', href=True)
                       if a.get_text(' ', strip=True) == 'Anna Auria (2017)' and doi in a['href']]
            assert len(anchors) == 1
            # Only identifiers, author/adviser, thesis type and issue metadata.
            raw_path = BASE / 'legacy-source-bytes/a970f3f746616863bf18bfc736323b0b5d8444c86faca5177f3f14afb02697b9'
            assert sha(raw_path) == raw_path.name
            assert doi.encode() in raw_path.read_bytes()
            p = proof(student['url'], student['sha256'], student['quote'])
            heading = proof(student['url'], student['sha256'], 'Past EPFL PhD Students')
            episode = dict(type='researched_membership', role='phd_alumnus', years=[2017], sources=[p, heading],
                           years_basis='owned_printed_doctoral_alumni_point_exact_same_formal_thesis_DOI',
                           programme_span_not_asserted=True, degree_conferral_not_asserted=True)
            c = add_to_existing(pi, full, episode, dict(owned_anchor_href=anchors[0]['href'], institutional_original_sha256=raw_path.name,
                                                        DOI=doi, existing_institutional_author='Auría Rasclosa, Anna', issue_year=2017))
        else:
            full = 'Aryo Lotfi Jandaghi'
            matched = [(k, r) for k, r in native.items() if k[0] == pi and r['name'] == full]
            assert len(matched) == 1
            key, row = matched[0]
            assert any(r.get('role') == 'phd_alumnus' and r.get('years') == [2025] for r in row['relations'])
            assert any(r['type'] == 'thesis_adviser' and r['years'] == [2025] for r in row['relations'])
            c = dict(case_id=None, name=full, R8_native_member=row,
                     qualification='Existing owned2025 alumnus point and exact institutional2025 author/director metadata already retain the short-name source episode; no scientific mutation required. The shared head/group-leader card alone would not assign an adviser.')
        protections.append(dict(removed_unapplied_case_id=case['case_id'], source_name=short, pi=pi,
                                existing_native_name=full, existing_member=c['R8_native_member'],
                                replacement_correction_case_id=c['case_id'], original_unapplied_proposal=case,
                                independent_review=dict(file=rejection_path.name, sha256=sha(rejection_path)),
                                qualification='Positive exact profile-URI or formal-thesis identifier evidence protects the existing identity; no new person or new global alias introduced.'))

    history = [
        ('Gian Gentinetta', 'phd', 'https://web.archive.org/web/20250215233216id_/https://www.epfl.ch/labs/cqsl/people/', '507977cca894f036a24275512feb27c1c9f6be48c07170f844bd12bc6640bf67', 'Gian Gentinetta Position Doctoral Assistant'),
        ('Clemens Giuliani', 'phd', 'https://web.archive.org/web/20250215233216id_/https://www.epfl.ch/labs/cqsl/people/', '507977cca894f036a24275512feb27c1c9f6be48c07170f844bd12bc6640bf67', 'Clemens Giuliani Position Doctoral Assistant'),
        ('Marcela Delgado Velasco', 'phd', 'https://web.archive.org/web/20250210195112id_/https://www.epfl.ch/labs/ldm/about/people/', '191e524547442935af2f320eef493dc5ab5f2a8484a37d2e5dc1590914c1f75f', 'Marcela Delgado Velasco Position Doctoral Assistant'),
        ('Samuele Piccinelli', 'visiting', 'https://web.archive.org/web/20250215233216id_/https://www.epfl.ch/labs/cqsl/people/', '507977cca894f036a24275512feb27c1c9f6be48c07170f844bd12bc6640bf67', 'Samuele Piccinelli Position Guest PhD Student'),
    ]
    for name, role, url, raw_sha, quote in history:
        matched = [c for c in corrections.values() if c['name'] == name]
        assert len(matched) == 1
        c = matched[0]
        old_sha = digest(c['correction'])
        p = proof(url, raw_sha, quote)
        assert not any(r.get('role') == role and 2025 in r.get('years', []) for r in c['correction']['relations'])
        c['correction']['relations'].append(dict(type='researched_membership', role=role, years=[2025], sources=[p],
                                               years_basis='actual_archived_person_local_student_card_same_URI_as_later_card',
                                               programme_span_not_asserted=True, degree_conferral_not_asserted=True))
        c['correction']['roles'] = list(dict.fromkeys(r['role'] for r in c['correction']['relations'] if r.get('role')))
        c['correction']['evidence'].append(p)
        c['correction']['reason'] += ' Preserve the separately verified archived2025 student observation; later guest/nonstudent status does not erase the earlier role.'
        c['historical_source_revision'] = dict(independent_rejection=dict(file=rejection_path.name, sha256=sha(rejection_path)), previous_unapplied_correction_sha256=old_sha, added_episode_source=p)
        changed.append(c['case_id'])

    filip = next(c for c in corrections.values() if c['name'] == 'Filip Dorm')
    guest_source = proof('https://www.epfl.ch/labs/eceo/eceo/team/',
                         'eb5f675ef18d631b5ee9f91ce0ba6eb968f06511df58fcef795aafd133ce575e',
                         'Filip Dorm Invited guest')
    guest_relations = [r for r in filip['correction']['relations'] if r.get('role') == 'visitor' and r.get('years') == [2025, 2026]]
    assert len(guest_relations) == 1
    guest_relation = guest_relations[0]
    filip['correction'].setdefault('source_holds', []).append(dict(original_relation=copy.deepcopy(guest_relation),
        qualification='Live2026 InvitedGuest card does not date a visitor episode to2025. The actual archived2025 DoctoralAssistant observation is independently retained.'))
    guest_relation.update(years=[2026], years_basis='actual_current_owned_invited_guest_card_2026', programme_span_not_asserted=True)
    if guest_source not in guest_relation['sources']:
        guest_relation['sources'].append(guest_source)
    filip['correction']['evidence'].append(guest_source)
    filip['correction']['reason'] += ' Keep the real doctoral2025 observation and narrow the later InvitedGuest source to its actual2026 observation; no visitor2025 inferred from capture-year aggregation.'
    assert any(r.get('role') == 'phd' and r['years'] == [2025] and any(s['sha256'].startswith('cbde8c5f') for s in r['sources']) for r in filip['correction']['relations'])
    changed.append(filip['case_id'])

    additions = collections.defaultdict(list)
    for c in result['new_membership_cases']:
        additions[c['pi']].extend(m['student'] for m in c['memberships'])
    addition_groups = [dict(pi=pi, students=copy.deepcopy(students), note='Exact revised consolidated EPFL source additions; all source/identity guards and independent review retained in the bound proposal.') for pi, students in sorted(additions.items())]
    few_rows = list(E.find('epfl', 'few-students-evidence.json'))
    existing_groups = {r[-1]['pi']: r for r in few_rows}
    assert len(existing_groups) == len(few_rows)
    operations = []
    for group in addition_groups:
        old = existing_groups.get(group['pi'])
        full = copy.deepcopy(old[-1]) if old else copy.deepcopy(group)
        if old:
            full['students'].extend(copy.deepcopy(group['students']))
            assert all(full[k] == v for k, v in old[-1].items() if k != 'students')
            assert full['students'][:len(old[-1]['students'])] == old[-1]['students']
        operations.append(dict(pi=group['pi'], action='supersede' if old else 'add',
                               supersedes_evidence_id=old[0] if old else None,
                               before_record=old[-1] if old else None,
                               before_record_sha256=digest(old[-1]) if old else None,
                               record=full, case_ids=[c['case_id'] for c in result['new_membership_cases'] if c['pi'] == group['pi']]))
    assert sum(op['action'] == 'supersede' for op in operations) == 5
    assert sum(len(op['before_record']['students']) for op in operations if op['before_record']) == 36
    result.pop('few_students_records')
    result['few_students_addition_groups'] = addition_groups
    result['few_students_store_operations'] = operations
    result['correction_cases'] = sorted(corrections.values(), key=lambda c: c['case_id'])
    # Freeze the established builder's display-name normalization without
    # changing source literals or the IDs generated before normalization.
    fixture = collections.defaultdict(dict)
    for c in result['new_membership_cases']:
        rels = [dict(type='researched_membership', role=m['student']['role'], years=m['student']['years'],
                     sources=S.researched_sources(m['student']) + S.reviewed_additional_sources(m['student']))
                for m in c['memberships']]
        fixture[c['pi']][c['expected_new_student_id']] = dict(person=c['expected_new_student_id'], name=c['name'],
            roles=list(dict.fromkeys(r['role'] for r in rels)), relations=rels, identityScope='lab')
    ctx = SimpleNamespace(pis=[dict(pi=pi) for pi in fixture], n=collections.defaultdict(int), initials_merges=[])
    assert S.merge_within_lab(ctx, fixture) == 0
    normalizations = []
    for c in result['new_membership_cases']:
        row = fixture[c['pi']][c['expected_new_student_id']]
        c['expected_native_name'] = row['name']
        c['expected_native_aliases'] = row.get('aliases', [])
        if row['name'] != c['name']:
            normalizations.append(dict(case_id=c['case_id'], literal_source_name=c['name'], expected_native_name=row['name'], expected_native_aliases=row.get('aliases', [])))
    assert len(normalizations) == 2
    result['expected_builder_display_normalizations'] = normalizations
    result['protected_existing_identities'] = protections
    result['previous_rejected_proposal'] = dict(file=before_path.name, sha256=sha(before_path))
    result['required_independent_rejection'] = dict(file=rejection_path.name, sha256=sha(rejection_path))
    result['authoritative_evidence_store'] = str(E.store_path('epfl').resolve())
    result['unapplied_revision'] = dict(removed_new_person_case_ids=[c['case_id'] for c in removed],
                                       modified_existing_correction_case_ids=changed,
                                       added_existing_correction_case_ids=[c['replacement_correction_case_id'] for c in protections if c['replacement_correction_case_id']],
                                       evidence_group_representation='Five whole-group guarded supersedes preserve36old entries and all old group fields; other new PI groups append. Addition-only groups are diagnostic deltas, not store postimages.',
                                       no_other_scientific_mutations=True)
    result['all_case_ids'] = [c['case_id'] for c in result['identity_cases'] + result['correction_cases'] + result['new_membership_cases']]
    result['counts'] = dict(identities=2, guarded_corrections=len(corrections), new_people=len(result['new_membership_cases']),
                            new_source_observations=sum(len(c['memberships']) for c in result['new_membership_cases']),
                            few_student_store_records=len(operations), few_group_supersedes=5, preserved_old_few_entries=36,
                            all_exact_cases=len(result['all_case_ids']), superseded_unapplied_narrow_drafts=14)
    assert result['counts']['new_people'] == 394 and len(corrections) == 188 and len(result['all_case_ids']) == 584
    unchanged = 0
    for old in before['correction_cases']:
        now = corrections[old['correction']['pi'], old['correction']['student']]
        if old['case_id'] not in changed:
            assert old == now
            unchanged += 1
    assert unchanged == 181
    for layer, rows in [('student-corrections', [c['correction'] for c in corrections.values()]), ('few-students-evidence', [op['record'] for op in operations])]:
        assert not validate(rows, json.loads((REPORT.parents[2] / f'schemas/{layer}.schema.json').read_text()))
    result['status'] = 'frozen_v2_pending_full_gather_replay_exhaustive_exact_independent_review_and_new_fresh20'
    result['qualification'] = 'Revision of rejected unapplied v1 only. Three exact identity protections prevent duplicate admissions; two guarded existing-member observations, four historical student-role points and the Filip2025doctoral/2026guest transition preserve source history. Five full-group supersedes prevent legacy-writer loss. All other scientific objects unchanged. No scientific store/native write or passing Stage6 claim; a new exact independent approval and fresh20 bound to this exact artifact are mandatory.'
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), counts=result['counts'], unchanged_old_corrections=unchanged)))


if __name__ == '__main__':
    main()
