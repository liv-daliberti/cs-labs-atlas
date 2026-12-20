"""Prepare guarded R8 role/date repairs; never write the evidence store."""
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
GCM = ('https://www.epfl.ch/labs/gcm/team/',
       '8dd20f149b9a8dea54ba900ea6aaddf3515e0ce392da154c7408cc23ff18a10d')
LTS4 = ('https://www.epfl.ch/labs/lts4/people/people-former/',
        '8c87f93bbc50b1f5ebfb904e911b0bbde7ab4c8dbd93f859edfabf81cf1890df')
CRISTI = ('https://sites.google.com/view/andres-cristi/mentoring',
          '67dda9e5815a7eb2ac529d482093866c386233e041c0857dc1276d6225d4d32f')
SACS = ('https://www.epfl.ch/labs/sacs/people/',
        '65db3ec0f3df33b90bf55459a54cb7de7ce61cb9204fdd28fd193ee4a00279b9')
SCHWALLER = ('https://schwallergroup.github.io/team.html',
             'b8310d812d91c4a859f70c3a8c98f9ebf1d58137b710e8f6287a58ce267aa7d4')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def proof(source, quote):
    version = H['original'](*source)
    assert version and R.norm_text(quote) in R.page_text(version['raw']), (source, quote)
    return dict(url=source[0], sha256=source[1], quote=quote)


def episode(role, years, source, quote, heading=None, **qualifications):
    sources = [proof(source, quote)]
    if heading:
        sources.append(proof(source, heading))
    return dict(type='researched_membership', role=role, years=years, sources=sources,
                programme_span_not_asserted=len(set(years)) == 1, **qualifications)


def main():
    output = REPORT / 'proposed-r8-role-date-repairs.v2.json'
    assert not output.exists(), 'Preserve frozen proposals'
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    probe = json.loads(probe_path.read_text())
    preimages = {(r['pi'], r['student']): r for r in probe['members']}
    old_probe = json.loads((BASE / 'all-member-preimages-final-repair-inputs-r2.json').read_text())
    for row in old_probe['members']:
        assert preimages[row['pi'], row['student']] == row
    native_path = P.data('students.json', 'epfl')
    native = json.loads(native_path.read_text())
    corrections_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    corrections = json.loads(corrections_path.read_text())
    cases, additions, protected = [], [], []

    def member(pi, name):
        matched = [r for r in native[pi] if r['name'] == name]
        assert len(matched) == 1, (pi, name)
        return matched[0]

    def repair(pi, name, relations, reason, evidence=None, holds=None):
        before = member(pi, name)
        preimage = preimages[pi, before['person']]
        old = [r for r in corrections if r.get('school') == 'epfl' and r.get('pi') == pi
               and r['student'] in [before['person']] + preimage['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1, (pi, name)
        sources = evidence or [s for rel in relations or [] for s in rel['sources']]
        decision = dict(school='epfl', pi=pi, student=before['person'],
                        action='replace_relations' if relations else 'drop',
                        expected_member_sha256=preimage['expected_member_sha256'],
                        reason=reason, evidence=sources)
        if relations:
            decision.update(relations=relations, roles=list(dict.fromkeys(r['role'] for r in relations)))
        if holds:
            decision['source_holds'] = holds
        cases.append(dict(case_id=f'{pi}|{before["person"]}|R8-role-date', name=name,
                          correction=decision, pre_correction_member=preimage['pre_correction_member'],
                          R8_native_member=before, supersedes_existing_correction=old[0] if old else None))

    # The full dated GCM visitor/intern cohort, including a later staff role.
    facts = json.loads((REPORT / 'proposed-r8-error-source-cohort-facts.json').read_text())
    gcm = next(s for s in facts['sources'] if s['pi'] == 'Mark Pauly')
    years_by_name = {
        'Zoë Marschner': [2026], 'Yuanpeng Liu': [2025], 'Lei Shu': [2023],
        'Liane Makatura': [2017, 2018], 'Lana Yang-Maccini': [2026],
        'Ziyu (Alice) Wei': [2025], 'Janet Qian': [2024], 'Jae Yoon (David) Cha': [2023],
        'Hang (Hesper) Yin': [2021], 'Yuwei Xiao': [2019], 'Jie Pan': [2019],
        'Jean Jouve': [2019], 'Xiaofei Wang': [2018], 'Yingying (Samara) Ren': [2018],
        'Anna Goncharova': [2018],
    }
    assert {e['source_name'] for e in gcm['entries']} == set(years_by_name)
    for entry in gcm['entries']:
        name = entry['source_name']
        role = 'visitor' if entry['section'] == 'Visitors' else 'intern'
        new = episode(role, years_by_name[name], GCM, entry['quote'], entry['section'],
                      years_basis='explicit_person_local_visit_or_internship_dates')
        matches = [r for r in native['Mark Pauly'] if R.name_match(name, r['name'])]
        if not matches:
            assert name == 'Hang (Hesper) Yin'
            additions.append(dict(case_id='Mark Pauly|Hang (Hesper) Yin|missing-dated-intern', pi='Mark Pauly',
                                  student=dict(name=name, role=role, years=years_by_name[name],
                                               relationship='membership', lab_scoped_identity=True,
                                               url=GCM[0], sha256=GCM[1], quote=entry['quote'],
                                               role_heading=entry['section'], heading_quote=entry['section'],
                                               additional_sources=[proof(GCM, 'Mark Pauly Position Full Professor')],
                                               note='Printed summer internship2021; no capture-year dating, degree or personal-adviser claim.')))
            continue
        assert len(matches) == 1
        before = matches[0]
        if name in {'Zoë Marschner', 'Lana Yang-Maccini'}:
            protected.append(dict(pi='Mark Pauly', member=before, reason='Existing episode has correct role and printed year.'))
            continue
        relations = [new]
        if name == 'Yuanpeng Liu':
            relations.append(episode('researcher', [2026], GCM, 'Yuanpeng Liu Position Scientist',
                                     years_basis='exact_current_owned_staff_card_capture'))
        if name == 'Yingying (Samara) Ren':
            relations = copy.deepcopy(before['relations']) + [new]
        repair('Mark Pauly', before['name'], relations,
               'Use the complete person-local GCM date, not a neighboring person or capture year. Preserve the separate positive staff/doctoral episode where supported.')

    repair('Pascal Frossard', 'Laura Toni',
           [episode('researcher', [2016], LTS4,
                    'Laura Toni , PhD, senior researcher, 2012-2016', 'Researchers',
                    years_basis='explicit_senior_researcher_interval_intersection_with_2016_2026')],
           'The PhD is a possessed credential; the explicit2012–2016 role is senior researcher, not doctoral student or advising. Preserve the2016 in-window staff membership.')
    repair('Pascal Frossard', 'Xue Zhang',
           [episode('visiting', [2016, 2017], LTS4,
                    'Xue Zhang, PhD student, Beijing Jiaotong University, 2015-2017',
                    'Visitors & Research interns', years_basis='explicit_hosted_visitor_period_intersection_with_window')],
           'A visiting doctoral student from Beijing Jiaotong University is hosted membership, role visiting under R-STU-17; no EPFL PhD degree or permanent programme inferred.')
    linx = ('https://www.epfl.ch/labs/linx/people/alumni/',
            '1ac20784eb796dc1ce689008dc02ff2d5fe862ea7e61e90602f84bf2e8fa0b0a')
    repair('Michael C. Gastpar', 'Zhijie Ren', None,
           'Hold this EPFL episode: the cited own alumni entry explicitly dates a2016 Delft doctorate. It does not prove EPFL membership or degree. The foreign positive source and immutable preimage remain; no universal absence asserted.',
           evidence=[proof(linx, 'Zhijie Ren, PhD 2016 Delft University of Technology')])

    # All actionable role errors in the complete independently read visiting ledger.
    ledger_path = REPORT / 'independent-visiting-role-source-facts.json'
    ledger = json.loads(ledger_path.read_text())
    indexed = {(c['pi'], c['name']): c for c in ledger['cases']}
    for pi, name in [('Ken Holstein', 'Yuanhao Zhang'), ('Philippe Schwaller', 'Juliette Fenogli')]:
        finding = indexed[pi, name]
        before = member(pi, name)
        relations = copy.deepcopy(before['relations'])
        for relation in relations:
            relation.update(type='researched_membership', role=finding['source_safe_episode_role'])
        holds = None
        if name == 'Juliette Fenogli':
            old_source = (SCHWALLER[0], '1de3ca671ebfe1b13a73d7cbc5f877a671b72ad9407059ba92896193b015c71c')
            holds = [dict(source=proof(old_source, 'Juliette Fenogli'),
                          role_heading='Visiting PhD Students',
                          qualification='Positive undated former visiting episode. Do not date the visit to the2026 capture or infer degree/conferral.')]
        repair(pi, name, relations, finding['source_facts_and_qualifications'], holds=holds)
    lucian = member('George Candea', 'Lucian Mogosanu')
    relations = copy.deepcopy(lucian['relations'])
    for relation in relations:
        relation.update(type='researched_membership', role='visiting')
    repair('George Candea', 'Lucian Mogosanu', relations,
           'The original dated2016 PhD-students entry explicitly says in exchange. Represent this episode as visiting membership under R-STU-17; preserve its lab identity and2016 evidence.')
    marie_source = ('https://web.archive.org/web/20230315103151id_/https://www.epfl.ch/labs/sacs/people/',
                    'db2868b19e925ecd57a6383de014b47b76c76947c4dae107064e15ed26e82c26')
    repair('Anne-Marie Kermarrec', 'Marie Reinbigler',
           [episode('visiting', [2023], marie_source, 'Marie Reinbigler Guest PhD Student',
                    years_basis='actual_archived_current_guest_card_observation')],
           'Own March2023 original explicitly types Guest PhD Student and guest from Telecom SudParis. Role visiting/membership, not permanent PhD or advising.')
    for name in ['Tiago Oliveira Marques', 'Ioannis Dorkofikis', 'Alireza Danaei',
                 'Yifan Zhou', 'Yilin Kong', 'Simone Palazzotto', 'Elias Mir']:
        finding = indexed['Andrés Cristi', name]
        role, years = finding['source_safe_episode_role'], finding['source_safe_years']
        before = member('Andrés Cristi', name)
        candidates = before['relations']
        # First quote contains the complete own entry; the later collector
        # duplicate ends at the name after unrelated visiting context.
        quote = candidates[0]['sources'][0]['quote']
        if role == 'student':
            quote = 'Semester Projects ' + name + (' (Fall 2025)' if name == 'Elias Mir'
                                                  else ' (Fall 2026)' if name == 'Yifan Zhou' else ' (Spring 2026)')
            # Names are interleaved in the raw block: bind the literal local
            # entry and its independently scoped section as separate quotes.
            quote = quote.removeprefix('Semester Projects ')
        repair('Andrés Cristi', name,
               [episode(role, years, CRISTI, quote, 'Semester Projects' if role == 'student' else None,
                        years_basis='explicit_person_local_project_or_internship_date')],
               finding['source_facts_and_qualifications'])
    repair('Andrés Cristi', 'Samuel Boite', None,
           indexed['Andrés Cristi', 'Samuel Boite']['source_facts_and_qualifications'],
           evidence=[proof(CRISTI, 'Samuel Boite (Mar-Jun 2024), intern, Universidad de Chile.')])
    rasmus_holds = [dict(source=proof(SACS, 'Rasmus Moorits Veski Doctoral Assistant'),
                        qualification='Positive same-page doctoral title retained; sequence/exclusive degree status unresolved against explicit MSc semester-project entry.')]
    repair('Anne-Marie Kermarrec', 'Rasmus Moorits Veski',
           [episode('student', [2026], SACS, 'Rasmus Moorits Veski (MSc Semester Project)',
                    years_basis='current_owned_student_observation_degree_role_conflict',
                    degree_role_unresolved=True)],
           indexed['Anne-Marie Kermarrec', 'Rasmus Moorits Veski']['source_facts_and_qualifications'], holds=rasmus_holds)
    junwu = copy.deepcopy(member('Philippe Schwaller', 'Junwu Chen')['relations'])
    junwu += [episode('phd', list(range(2022, 2027)), SCHWALLER,
                      'Dr. Junwu Chen, August 2022–November 2026', 'PhD Students',
                      years_basis='explicit_person_local_doctoral_lab_period', degree_conferral_not_asserted=True),
              episode('postdoc', [2026], SCHWALLER, 'Dr. Junwu Chen Since November 2026',
                      'Postdoctoral Researchers', years_basis='explicit_later_postdoc_start_2026')]
    repair('Philippe Schwaller', 'Junwu Chen', junwu,
           'Preserve the independently supported earlier PhD episodes and explicit2022–November2026 doctoral period; add the distinct postdoc since November2026. Same-lab image identity is verified in the source review; no legal conferral date inferred.')

    assert len({(c['correction']['pi'], c['correction']['student']) for c in cases}) == len(cases)
    schema = json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text())
    assert not validate([c['correction'] for c in cases], schema)
    few_schema = json.loads((REPORT.parents[2] / 'schemas/few-students-evidence.schema.json').read_text())
    assert not validate([dict(pi=a['pi'], students=[a['student']]) for a in additions], few_schema)
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_exact_independent_source_review', scientific_inputs_changed=False,
                  native_job=33026033, students_sha256=sha(native_path),
                  corrections_input_sha256=sha(corrections_path), preimage_probe_sha256=sha(probe_path),
                  visiting_source_review=dict(file=ledger_path.name, sha256=sha(ledger_path)),
                  previous_unapplied_proposal_sha256=sha(REPORT / 'proposed-r8-role-date-repairs.json'),
                  cases=cases, new_membership_cases=additions, protected_cases=protected,
                  qualification='No mutation or final audit approval. Exact guards bind complete pre-correction members. Existing corrections must be superseded, never stacked after changing a guarded member. Full GCM, LTS4 and LINX source-cohort review and any additional v2 role findings remain required before application and R9.')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(output), sha256=sha(output), corrections=len(cases), additions=len(additions))))


if __name__ == '__main__':
    main()
