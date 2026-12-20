"""Prepare ASL historical/current episodes without importing whole-career school claims."""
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
    out = REPORT / 'proposed-asl-source-episode-repairs.json'
    assert not out.exists(), 'Preserve frozen proposals'
    facts_path = REPORT / 'independent-current-person-card-source-facts.v2.json'
    erratum = REPORT / 'independent-current-person-card-source-facts.v2.erratum.json'
    assert sha(erratum) == '9d73bc85dfa9ac5680b5d93e9487a65280972d08cc8e85ac61e8c2dd4a1b349f'
    reviewed = json.loads(facts_path.read_text())
    pi = 'Ali H. Sayed'
    native_path = P.data('students.json', 'epfl')
    native = {r['name']: r for r in json.loads(native_path.read_text())[pi]}
    probe_path = BASE / 'all-member-preimages-r8-repair-inputs.json'
    preimages = {r['student']: r for r in json.loads(probe_path.read_text())['members'] if r['pi'] == pi}
    corr_path = E.shared_dir(P.CODE) / 'student-corrections.json'
    corr = [r for r in json.loads(corr_path.read_text()) if r.get('school') == 'epfl' and r.get('pi') == pi]
    receipts = reviewed['ASL_exact_native_cited_original_episode_receipts']
    sources = {r['source']['sha256']: r['source'] for r in receipts}
    current = next(p for p in reviewed['manual_unparsed_complete_rosters']
                   if p['family'] == 'asl' and p['source']['sha256'].startswith('205ba0bc'))
    old2025 = next(p for p in reviewed['manual_unparsed_complete_rosters']
                   if p['family'] == 'asl' and p['source']['year'] == 2025)
    sources[old2025['source']['sha256']] = old2025['source']
    v2026 = current['source']['sha256']
    v2025 = old2025['source']['sha256']
    v2022 = 'c2e33872737387a857896ea4b62bc4381ffa5d6c702fdbcf5046cd228a844e30'
    v2019 = 'beca84c2d03d9ea8dadea18150db12fc533879dfb9019f5442a2cd464b5d6efc'
    profile = '3cce917249ca489682407bfe44dceabb583989624a1cc62096aa73f3fbc4600f'

    def proof(raw_sha, quote):
        source = sources[raw_sha]
        url = source.get('source_url') or source['url']
        version = H['original'](url, raw_sha)
        assert version and R.norm_text(quote) in R.page_text(version['raw']), (raw_sha, quote)
        return dict(url=url, sha256=raw_sha, quote=quote)

    def event(role, years, raw_sha, quote, heading=None, **flags):
        evidence = [proof(raw_sha, quote)]
        if heading:
            evidence.append(proof(raw_sha, heading))
        return dict(type='researched_membership', role=role, years=years, sources=evidence,
                    programme_span_not_asserted=len(set(years)) == 1, **flags)

    def card(name, year, role, raw_sha=None, quote_name=None, **flags):
        raw_sha = raw_sha or {2019: v2019, 2022: v2022, 2025: v2025, 2026: v2026}[year]
        title = 'Doctoral Student' if role == 'phd' or flags.get('student_period_unproven') else 'Post-doc'
        return event(role, [year], raw_sha, (quote_name or name) + ' ' + title,
                     years_basis='actual_archived_or_live_owned_current_card_observation', **flags)

    def graduate(name, year, **flags):
        return event('phd_alumnus', [year], profile, f'{name} ({year})', 'Past EPFL PhD Students',
                     years_basis='printed_owned_EPFL_doctoral_alumni_year', degree_conferral_not_asserted=True, **flags)

    cases = []
    def add(name, relations, reason, holds=None, extra_proof=None):
        before = native[name]
        pre = preimages[before['person']]
        old = [r for r in corr if r['student'] in [before['person']] + pre['pre_correction_member'].get('merged', [])]
        assert len(old) <= 1
        evidence = [p for rel in relations or [] for p in rel['sources']] + (extra_proof or [])
        decision = dict(school='epfl', pi=pi, student=before['person'],
                        action='replace_relations' if relations else 'drop',
                        expected_member_sha256=pre['expected_member_sha256'], reason=reason, evidence=evidence)
        if relations:
            decision.update(relations=relations, roles=list(dict.fromkeys(r['role'] for r in relations)))
        decision['source_holds'] = holds or []
        cases.append(dict(case_id=f'{pi}|{before["person"]}|ASL-source-episodes', name=name,
                          correction=decision, pre_correction_member=pre['pre_correction_member'],
                          R8_native_member=before, supersedes_existing_correction=old[0] if old else None))

    for name, card_name, raw_end in [('Ping Hu', 'Ping Hu', 'Dec.'), ('Ying Cao', 'Cao Ying', 'Nov.')]:
        quote = f'{name} (Sep. 2020-{raw_end} 2025), postdoc scholar, EPFL'
        relations = [event('phd', list(range(2020, 2026)), v2026, quote, 'Former Ph.D. Students',
                           years_basis='explicit_EPFL_era_person_local_doctoral_lab_period'),
                     card(name, 2022, 'phd', quote_name=card_name),
                     card(name, 2025, 'phd', quote_name=card_name),
                     graduate(name, 2026, competing_lab_doctoral_end_label=2025),
                     card(name, 2026, 'postdoc', quote_name=card_name)]
        add(name, relations,
            'Separate the printed2020–2025 doctoral lab period from current postdoc2026. Preserve the owned2026 doctoral-alumni label as a competing printed event; no unique legal conferral date and no postdoc2020–2025 inferred.',
            holds=[dict(printed_lab_doctoral_end=2025, printed_owned_alumni_year=2026,
                        qualification='Both literal observations retained; they do not prove an exclusive legal programme/degree end date.')])
    add('Virginia Bordignon',
        [event('phd', list(range(2018, 2023)), v2026,
               'Virginia Bordignon (Sep. 2018-Oct. 2022), Logmind, Lausanne, Switzerland', 'Former Ph.D. Students',
               years_basis='explicit_person_local_EPFL_era_doctoral_lab_period'),
         card('Virginia Bordignon', 2019, 'phd'), graduate('Virginia Bordignon', 2022),
         event('postdoc', [2022, 2023, 2024], v2026,
               'Virginia Bordignon (2022-2024), Logmind, Switzerland', 'Former Post-Doctoral Scholars',
               years_basis='explicit_person_local_postdoc_period')],
        'Use Virginia’s own doctoral2018–2022 and postdoc2022–2024 periods. The earlier2019 postdoc start was borrowed from another person.')
    add('Valentina Shumovskaia',
        [card('Valentina Shumovskaia', 2022, 'phd'), graduate('Valentina Shumovskaia', 2024),
         card('Valentina Shumovskaia', 2025, 'member', student_period_unproven=True,
              source_qualification='Actual later doctoral-title group mention after owned degree2024; continued student programme remains unproven.')],
        'Preserve actual2022 doctoral membership and owned2024 alumnus event. Qualify the later2025 doctoral-card group mention instead of asserting a continuous2022–2025 PhD programme.',
        holds=[dict(source_name='Valentina Shmuvoskaia', source=proof(v2026, 'Valentina Shmuvoskaia (Sep. 2020-Sep. 2024)'),
                    qualification='Separate literal source spelling also has a native record. No merge or transfer of its full interval without a positive source identity bridge.')])
    add('Lucas Cassano', [card('Lucas Cassano', 2019, 'phd'), card('Lucas Cassano', 2022, 'postdoc')],
        'Split the actual2019 doctoral observation and actual2022 postdoc observation. Do not extend the PhD through the later staff year or assign the pre-EPFL2014 programme prefix to EPFL.',
        holds=[dict(source=proof(v2026, 'Lucas Cassano (Sep. 2014-Sep. 2020), Amazon. Luxemburg.'),
                    qualification='Raw doctoral career period retained; early years begin before the PI’s EPFL appointment and do not by themselves prove individual EPFL hosting.')])
    add('Stefan Vlaski',
        [card('Stefan Vlaski', 2019, 'phd'),
         event('postdoc', [2019, 2020, 2021], v2026,
               'Stefan Vlaski (2019-2021), faculty member at Imperial College, London', 'Former Post-Doctoral Scholars',
               years_basis='printed_person_local_EPFL_era_postdoc_period'),
         card('Stefan Vlaski', 2022, 'postdoc',
              source_qualification='Independent actual2022 current postdoc observation; later printed historical end2021 is a competing label, not a unique employment end.')],
        'Do not extend the doctoral period to the actual2022 postdoc observation. Preserve the independently observed later staff point and printed2019–2021 staff period with their end-label conflict.',
        holds=[dict(source=proof(v2026, 'Stefan Vlaski (2013-2019), faculty member at Imperial College, London.'),
                    qualification='Pre-EPFL doctoral career prefix retained without asserting EPFL membership before2017.')])
    for name in ['Haoyuan Cai', 'Malek Khammassi']:
        add(name, [card(name, 2025, 'phd'), card(name, 2026, 'phd')],
            'Represent the two independently recovered current doctoral cards as actual2025 and2026 observation points. No programme start or continuous interval inferred.')
    add('Ainur Zhaikhan',
        [card('Ainur Zhaikhan', 2022, 'phd'), card('Ainur Zhaikhan', 2025, 'phd'), graduate('Ainur Zhaikhan', 2025)],
        'Preserve actual2022/2025 doctoral observations and the owned2025 alumnus label; do not infer a continuous interval from the2022 capture alone.',
        holds=[dict(source=proof(v2026, 'Ainur Zhaikan (Sep. 2020-Oct. 2025)'),
                    qualification='Raw near-name programme label retained separately; no new global identity inference or unsupported2020 EPFL start.')])
    for name, period in [('Hawraa Salami', '2013-2019'), ('Bicheng Ying', '2014-2018'), ('Chung-Kai Yu', '2011-2017')]:
        p = proof(v2026, f'{name} ({period})')
        add(name, None,
            'Hold the active EPFL episode: the all-career former-doctoral entry begins before the PI’s July2017 EPFL appointment and supplies no independently verified individual EPFL host episode. Destination employment is not the historical lab role. Preserve positive doctoral-career evidence and the uncertain school attribution; no nonmembership or universal absence asserted.',
            holds=[dict(source=p, historical_role='phd', raw_period=period,
                        qualification='School/episode unproven across the PI’s UCLA/EPFL career; not an absence verdict.')], extra_proof=[p])
    for name, quote, years in [
        ('Visa Koivunen', 'Prof. Visa Koivunen (July 2022-July 2023), Aalto University, Finland', [2022, 2023]),
        ('Ricardo Merched', 'Prof. Ricardo Merched (Feb. 2018-Feb. 2019), University Federal of Rio de Janeiro, Brazil', [2018, 2019]),
    ]:
        add(name, [event('visitor', years, v2026, quote,
                         years_basis='explicit_person_local_professorial_visit_period')],
            'Preserve the complete printed professorial visit interval. This is a nonstudent visitor, not a PhD or postdoc period borrowed from another career section.')
    assert len(cases) == 14
    assert not validate([c['correction'] for c in cases],
                        json.loads((REPORT.parents[2] / 'schemas/student-corrections.schema.json').read_text()))
    protected_names = sorted(set(native) - {c['name'] for c in cases})
    result = dict(school='epfl', author='codex-epfl-stage06-20261219',
                  status='frozen_pending_final_consolidation_and_exact_independent_review',
                  scientific_inputs_changed=False, native_job=33026033, students_sha256=sha(native_path),
                  preimage_probe_sha256=sha(probe_path), corrections_input_sha256=sha(corr_path),
                  source_facts_sha256=sha(facts_path), required_source_binding_erratum_sha256=sha(erratum),
                  cases=cases, protected_native_members=[native[n] for n in protected_names],
                  appointment_context=next(p['periods'] for p in json.loads(P.data('pis.json', 'epfl').read_text()) if p['pi'] == pi),
                  qualification='All29 current ASL native records accounted for. In particular Mert/Guillermo/Elsa active source ownership is preserved per signed erratum: no unsupported wrong-thesis or Mert-postdoc repair compiled. The unproved Valentina spelling identity remains unmerged. Scope holds are not absence claims. New nonstudent roster names are not proposed as students. No scientific mutation or audit signoff.')
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(output=str(out), sha256=sha(out), cases=len(cases), protected=len(protected_names))))


if __name__ == '__main__':
    main()
