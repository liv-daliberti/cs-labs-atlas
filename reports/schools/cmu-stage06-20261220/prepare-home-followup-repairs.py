"""Prepare the bounded home-unit and primary-basis followup without scientific writes."""
import argparse
import copy
import gzip
import hashlib
import json
import re
import runpy
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
import census_overrides as CO
import evidence_store as E
import schema_check

AUTHOR = 'codex-epfl-v2-recall-review-20261220'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def binding(path):
    return {'path': str(path.resolve()), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def load(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit-report', type=Path, required=True)
    parser.add_argument('--positive-source-facts', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--render-out', type=Path, required=True)
    parser.add_argument('--diagnosis-out', type=Path, required=True)
    args = parser.parse_args()
    report_dir = Path(__file__).resolve().parent
    root = report_dir.parents[2]
    common = runpy.run_path(str(report_dir / 'prepare-exact-home-repairs.py'))
    read, render, original = common['read'], common['render'], common['original_metadata']
    base = P.SCRATCH / 'cmu-stage06-20261220'
    inventory_path = base / 'homes-original-inventory.json'
    inventory = load(inventory_path)
    inventory_by_name = {case['name']: case for case in inventory['cases']}
    previous_path = report_dir / 'proposed-home-repairs.v1.json'
    previous = load(previous_path)
    previous_targets = {case['name']: case for case in previous['cases']}
    generation_path = report_dir / 'private-home-generation-receipt.v1.json'
    generation = load(generation_path)
    homes_path = Path(generation['home_output']['path'])
    assert hashlib.sha256(homes_path.read_bytes()).hexdigest() == generation['home_output']['sha256']
    old_rows = load(homes_path)
    assert len(old_rows) == 495 and digest(old_rows) == previous['expected_homes_canonical_sha256']
    old_by_name = {row['name']: row for row in old_rows}
    reviewed = P.school_part('cmu', 'reviewed', root=root, layout='split')
    decisions_path = reviewed / 'home-department-decisions.json'
    rules_path = reviewed / 'home-department-rules.json'
    decisions, rules = load(decisions_path), load(rules_path)
    authoritative = E.rendered('cmu')
    assert authoritative[decisions_path.name] == decisions_path.read_text()
    assert authoritative[rules_path.name] == rules_path.read_text()
    census_path, additions_path, pis_path = [P.data(name, 'cmu') for name in
                                            ['census-faculty.json', 'census-additions.json', 'pis.json']]
    census, additions, pis = read(census_path), read(additions_path, []), read(pis_path)
    overrides = CO.section('cmu')
    with (root / 'schools/cmu.toml').open('rb') as handle:
        cfg = common['tomllib'].load(handle)
    baseline = render(census, additions, pis, rules, overrides, decisions, cfg)
    baseline_names = {row['name'] for row in baseline}
    omitted = [row for row in old_rows if row['name'] not in baseline_names]
    expected_omitted = {'Joern Dengjel', 'Farzaneh Derakhshan', 'Steven Dow', 'Aisling Kelliher', 'Jionghao Lin', 'Valentina Nisi', 'Nuno Nunes', 'Nikol Elisabet Rummel'}
    assert {row['name'] for row in omitted} == expected_omitted
    native_names = {pi['pi'] for pi in pis}
    assert all(overrides[row['name']].get('exclude') is True and row['name'] not in native_names for row in omitted)
    assert {row['name']: row for row in baseline} == {row['name']: row for row in old_rows if row['name'] in baseline_names}
    assert len(baseline) == 487
    excluded_projection = [{'before_home_row': row, 'before_home_row_sha256': digest(row),
                           'existing_census_override': overrides[row['name']],
                           'existing_census_override_sha256': digest(overrides[row['name']]),
                           'absent_existing_native_PI': True, 'no_new_eligibility_or_exclusion_decision': True}
                          for row in omitted]
    stores = []
    for name, *_ in P.DATA_FILES:
        if name.endswith('captures.sqlite'):
            path = P.data(name, 'cmu')
            if path.exists() and path not in stores:
                stores.append(path)
    cache, receipts = {}, {}
    mld_cases = []
    for case in inventory['cases']:
        evidence = case['before'].get('evidence') or {}
        url = evidence.get('url', '')
        if 'ml.cmu.edu' not in url or 'affiliated-faculty' not in url:
            continue
        text, receipt = original(evidence['sha256'], stores, cache)
        assert re.sub(r'\s+', ' ', evidence['quote']).strip() in text
        receipts[evidence['sha256']] = receipt
        name = case['name']
        status = ('needs_ranked_unit_repair' if name in {'Charles Kemp', 'Yuejie Chi'}
                  else 'already_repaired_by_signed41' if name in previous_targets
                  else 'existing_home_matches_literal_ranked_unit')
        mld_cases.append({'name': name, 'before_home_row_sha256': digest(case['before']),
                          'current_home_row_sha256': digest(old_by_name[name]),
                          'source_sha256': evidence['sha256'], 'source_url': url,
                          'literal_card': evidence['quote'], 'disposition': status,
                          'qualification': 'The MLD affiliated roster hosting unit is not automatically the professor ranked unit. Historical archive metadata is not a new2026 employment observation.'})
    assert len(mld_cases) == 7
    thesis_cases = []
    for case in inventory['cases']:
        if case['primary_source_family'] != 'student_degree_or_adviser_metadata':
            continue
        name = case['name']
        current = old_by_name.get(name)
        api = case.get('api_match') or {}
        if name not in baseline_names:
            status = 'already_excluded_nonPI_obsolete_home_projected_out_no_new_exclusion'
        elif name == 'Brandon Lucia':
            status = 'needs_ranked_ECE_repair_proved_by_own_faculty_metadata'
        elif name in previous_targets:
            status = ('prior_signed_home_repair' if previous_targets[name]['operation'] == 'home_repair'
                      else 'prior_signed_secondary_metadata_only_primary_not_recertified')
        elif current and current['home_department'] in api.get('units', []):
            status = 'existing_unit_association_corroborated_primary_rank_not_inferred_from_API'
        else:
            status = 'legacy_degree_provenance_does_not_affirm_home_no_new_disproof'
        thesis_cases.append({'name': name, 'before_home_row_sha256': digest(case['before']),
                             'current_home_row_sha256': digest(current) if current else None,
                             'source_sha256': case['before']['evidence']['sha256'],
                             'existing_original_receipt': case.get('primary_original'),
                             'existing_API_named_units': api.get('units', []),
                             'existing_ranked_source_candidate_hashes': [candidate['evidence'].get('sha256')
                                 for candidate in case['ranked_source_candidates']],
                             'disposition': status,
                             'qualification': 'A thesis author, adviser or committee and a thesis issuing department do not independently establish the professor ranked home. Existing association proof is qualified; lack of alternate original is not absence or a source-proven wrong unit. No source or student/paper claim is added from thesis methods.'})
    assert len(thesis_cases) == 148
    new_facts = [
        {'name': 'Charles Kemp', 'home': 'Psychology', 'also': ['MLD'],
         'sources': [{'url': inventory_by_name['Charles Kemp']['before']['evidence']['url'],
                      'sha256': '9d0ae260151ed8b74a35000d0a67ff6bc1cf953f62d28955f18256cc7c5fa480',
                      'quote': 'Charles Kemp Associate Professor, Psychology, Dietrich College of Humanities and Social Sciences',
                      'observed': '2018-03-14'}],
         'why': 'The2018 archived MLD affiliated faculty card explicitly places the ranked professorship in Psychology. MLD is retained as the affiliated unit. This is historical CMU home evidence, not current2026 employment or an extended appointment period.'},
        {'name': 'Brandon Lucia', 'home': 'ECE', 'also': ['CSD'],
         'sources': [{'url': 'https://brandonlucia.com/',
                      'sha256': '44cdad3028159f76445af1c9b7d96c4b5411736b6339b9d02a007a0563a2fd2d',
                      'quote': 'I am the CEO and co-Founder of Efficient Computer Company and a Full Professor in the department of electrical and computer engineering at Carnegie Mellon University.'},
                     {'url': 'https://abstract.ece.cmu.edu/',
                      'sha256': 'c3733c4d5e3e44b0b0b1f8b2f3b0667c709038498c4406f47402065e2dc79acf',
                      'quote': 'abstract is the research group of Prof. Brandon Lucia in the department of Electrical and Computer Engineering at Carnegie Mellon University'}],
         'why': 'Own faculty biography and own lab root explicitly identify the ECE professorship. The old thesis committee does not establish ranked CSD membership; the independent official directory does positively name a CSD faculty-unit association, which stays qualified secondary rather than ranked or primary.'},
        {'name': 'Yuejie Chi', 'home': 'ECE', 'also': ['MLD'],
         'superseded': 'CSD',
         'sources': [{'url': inventory_by_name['Yuejie Chi']['before']['evidence']['url'],
                      'sha256': 'f97d8ae04bb7f9294105ac1cb8c77204a6df5cb26a013ea7d0f1b4965705d469',
                      'quote': 'Yuejie Chi Associate Professor, Electrical & Computer Engineering, College of Engineering',
                      'observed': '2025-01-03'}],
         'why': 'Own archived MLD affiliated faculty card expressly names ranked ECE, not CSD. Keep MLD affiliation. Supersede the unsupported CSD reporting inference as old provenance, without asserting no CSD association or changing any school appointment periods; do not infer fresh2026 employment from retrieval.'},

        {'name': 'Ioannis Gkioulekas', 'home': 'RI', 'also': ['CSD', 'ECE'],
         'primary_unresolved': ['RI', 'ECE'], 'api_evidence': True, 'sources': [],
         'why': 'The named official faculty API supports RI and ECE unit associations but does not establish the previously asserted primary. Preserve the RI reporting choice and all prior secondary associations; distinguish association uncertainty from equal ranked appointments.'},
        {'name': 'Virgil Gligor', 'home': 'ECE', 'also': ['CSD', 'CyLab'],
         'primary_unresolved': ['ECE', 'CSD'], 'api_evidence': True, 'sources': [],
         'why': 'The named official faculty API supports ECE and CSD associations, plus CyLab. It does not affirm the previously stated formal primary. Keep ECE reporting, treat academic candidates as primary-unresolved, and retain CyLab as secondary; no equal-rank claim.'},
        {'name': 'Nihar Shah', 'home': 'MLD', 'also': ['CSD', 'ECE'],
         'primary_unresolved': ['MLD', 'CSD', 'ECE'], 'api_evidence': True, 'sources': [],
         'why': 'The named official faculty API positively lists MLD, CSD and ECE, but its order is not an owned-site first-listed proof. Preserve MLD reporting and all three unit associations with explicitly unresolved primary, without asserting equal ranked roles.'},
        {'name': 'Howie Choset', 'home': 'RI', 'also': ['MechE'],
         'primary_unresolved': ['RI', 'MechE'], 'api_evidence': True, 'sources': [],
         'why': 'The named official faculty API supports RI and Mechanical Engineering. It does not establish which unit is ranked or courtesy. Preserve RI reporting with primary unresolved and both associations visible; no equal ranked-role claim.'},
        {'name': 'Michael Kaess', 'home': 'RI', 'also': ['MechE'],
         'primary_unresolved': ['RI', 'MechE'], 'api_evidence': True, 'sources': [],
         'why': 'The named official faculty API supports RI and Mechanical Engineering. It does not establish which unit is ranked or courtesy. Preserve RI reporting with primary unresolved and both associations visible; no equal ranked-role claim.'},
        {'name': 'Beidi Chen', 'home': 'ECE', 'also': ['CSD'],
         'primary_unresolved': ['ECE', 'CSD'], 'api_evidence': True, 'sources': [],
         'why': 'The named official faculty API supports ECE and CSD, while the recovered owned laboratory biography gives only Professor at CMU without selecting a department. Preserve ECE reporting with both unit associations and explicitly unresolved primary; no equal ranked-role claim.'},
        {'name': 'Fernando De La Torre Frade', 'home': 'RI', 'also': ['ECE'],
         'primary_unresolved': ['RI', 'ECE'], 'api_evidence': True, 'sources': [],
         'why': 'The named official API lists a Research Professor associated with RI and ECE. The old RI laboratory registry identifies the lab and professor, but does not distinguish ranked or courtesy departmental roles. Preserve RI reporting with both named associations and explicitly unresolved primary, without equal-rank inference.'},
        {'name': 'Pedro Ferreira', 'home': 'Heinz', 'also': ['EPP'],
         'primary_unresolved': ['Heinz', 'EPP'],
         'sources': [{'url': 'https://web.archive.org/web/20210515114530id_/https://www.heinz.cmu.edu/faculty-research/profiles/ferreira-pedro',
                      'sha256': 'ccfbe25d774d61b8b09b21f6c7c21bbd256ccff93c12558fa97c9e8f07786fef',
                      'quote': 'Associate Professor of Information Systems (Joint appointment with Engineering and Public Policy)',
                      'observed': '2021-05-15'},
                     {'url': 'https://web.archive.org/web/20210515114530id_/https://www.heinz.cmu.edu/faculty-research/profiles/ferreira-pedro',
                      'sha256': 'ccfbe25d774d61b8b09b21f6c7c21bbd256ccff93c12558fa97c9e8f07786fef',
                      'quote': 'Assistant Professor at Heinz College and at the Department of Engineering and Public Policy at Carnegie Mellon University.',
                      'observed': '2021-05-15'}],
         'why': 'The official2021 own faculty profile explicitly names Heinz and EPP joint appointments. Preserve Heinz reporting and add the omitted EPP association with primary unresolved; historical source rank wording does not change the current PI rank or extend employment to2026.'},
        {'name': 'Jelena Kovačević', 'home': 'ECE', 'also': ['Biomedical Engineering'],
         'primary_unresolved': ['ECE', 'Biomedical Engineering'],
         'sources': [{'url': 'https://web.archive.org/web/20180412055627id_/http://www.ece.cmu.edu:80/directory/department/faculty/index.html',
                      'sha256': 'e70c610e23edc3734466dad7e0173e7563b11011267347299eb66080596b36ee',
                      'quote': 'Kovačević , Jelena Hamerschlag University Professor – ECE ; University Professor – BME',
                      'observed': '2018-04-12'}],
         'why': 'The official2018 ECE faculty row expressly names professorships in ECE and BME. Preserve ECE reporting, add the omitted BME association, and state primary unresolved. This is historical home evidence, not current2026 CMU employment or an extension of the PI appointment.'},
        {'name': 'Matthew O’Toole', 'home': 'RI', 'also': ['CSD'],
         'primary_unresolved': ['RI', 'CSD'],
         'sources': [{'url': 'http://www.cs.cmu.edu/~motoole2/',
                      'sha256': 'd16fa0d90abcbf01eef8026884092c631d1e428ed0e7e66a095d121a7e1e5e28',
                      'quote': 'I am an Associate Professor with the Robotics Institute and Computer Science Department at Carnegie Mellon University.'}],
         'why': 'The existing accepted exact-name/URI aliases bind the owned professor biography to the sampled curly-apostrophe key. It explicitly names RI and CSD without primary. Preserve RI reporting with unresolved primary. The separate straight-apostrophe home row remains untouched; no identity merge or absence assertion.'},
    ]
    cases, after_decisions = [], copy.deepcopy(decisions)
    with sqlite3.connect('file:' + str(P.store('cmu') / 'evidence.sqlite') + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        for fact in new_facts:
            name, proof = fact['name'], []
            before = old_by_name[name]
            for source in fact['sources']:
                text, receipt = original(source['sha256'], stores, cache)
                assert re.sub(r'\s+', ' ', source['quote']).strip() in text
                receipts[source['sha256']] = receipt
                item = dict(source, kind='academic_faculty_unit_metadata')
                if source['url'].startswith('https://web.archive.org/'):
                    item['capture_url'] = source['url']
                proof.append(item)
            if name == 'Brandon Lucia' or fact.get('api_evidence'):
                api = inventory_by_name[name]['api_match']
                assert fact['home'] in api['units']
                api_receipt = inventory['directory_api_receipt']
                with sqlite3.connect('file:' + api_receipt['store'] + '?mode=ro', uri=True) as api_db:
                    api_db.row_factory = sqlite3.Row
                    table = api_receipt['table']
                    assert re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', table)
                    rows = api_db.execute('SELECT * FROM ' + table + ' WHERE sha256=?',
                                          (api_receipt['sha256'],)).fetchall()
                    raw_options = []
                    for row in rows:
                        for field in ['content', 'raw_zlib', 'body']:
                            blob = dict(row).get(field)
                            if blob is None:
                                continue
                            blob = blob.encode() if isinstance(blob, str) else bytes(blob)
                            raw_options.append(blob)
                            for decode in [gzip.decompress, zlib.decompress]:
                                try:
                                    raw_options.append(decode(blob))
                                except (ValueError, OSError, EOFError, zlib.error):
                                    pass
                raw = next(raw for raw in raw_options
                           if hashlib.sha256(raw).hexdigest() == api_receipt['sha256'])
                receipts[api_receipt['sha256']] = dict(api_receipt, original_sha256_verified=True)
                own_match = re.search(r'\{[^{}]*"id"\s*:\s*"' + re.escape(api['record']['id']) + r'"[^{}]*\}', raw.decode('utf8'))
                assert own_match is not None
                own_literal = own_match.group(0)
                own_record = json.loads(own_literal)
                assert own_record['n'] == api['record']['n'] and own_record['aff'] == 'Faculty'
                assert own_record['dept'] == api['record']['dept']
                subject_quote = re.match(r'.*?"titl"\s*:\s*\[[^\]]*\]', own_literal).group(0)
                unit_quote = re.search(r'"dept"\s*:\s*\[[^\]]*\]', own_literal).group(0)
                for quote in [subject_quote, unit_quote]:
                    proof.append({'url': api_receipt['url'],
                                  'capture_url': api_receipt['capture_url'],
                                  'sha256': api_receipt['sha256'], 'quote': quote,
                                  'kind': 'qualified_faculty_unit_association_only',
                                  'subject_name': name, 'source_record_selector': {'id': api['record']['id']},
                                  'source_record_fields': api['record']})
            after = {'home_department': fact['home'], 'primary_stated': False,
                     'also_home_departments': fact['also'], 'home_department_evidence': proof,
                     'why_home_department': fact['why'] + ' Formal primary and equal tenure status are not asserted. Existing identities, eligibility, rank and periods stay unchanged.'}
            if fact.get('primary_unresolved'):
                after['primary_unresolved'] = fact['primary_unresolved']
            if fact.get('superseded'):
                after['superseded_home_department'] = fact['superseded']
                after['why_superseded_home_department'] = fact['why']
            previous = copy.deepcopy(decisions.get(name))
            matches = [dict(row) for row in db.execute(
                "SELECT e.id,e.container,e.entry_key,e.sub_key,e.record FROM evidence e JOIN layer l ON e.layer_id=l.layer_id WHERE l.name='home-department-decisions.json' AND (e.entry_key=? OR e.sub_key=?)", (name, name))]
            assert len(matches) == (1 if previous else 0)
            for match in matches:
                match['record'] = json.loads(match['record'])
                assert match['record'] == previous
            after_decisions[name] = after
            cases.append({'id': 'home-followup:' + name, 'name': name, 'operation': 'home_repair',
                          'before_home_row': before, 'before_home_row_sha256': digest(before),
                          'before_local_decision': previous, 'before_local_decision_sha256': digest(previous),
                          'active_store_preimages': matches,
                          'after_local_decision': after,
                          'supersede_evidence_id': matches[0]['id'] if matches else None,
                          'store_layer': 'home-department-decisions.json', 'store_container': 0,
                          'store_entry_key': name})
    errors = schema_check.validate(after_decisions, read(root / 'schemas/home-department-decisions.schema.json'))
    assert not errors, errors
    expected = render(census, additions, pis, rules, overrides, after_decisions, cfg)
    expected_by_name = {row['name']: row for row in expected}
    assert len(old_rows) == 495 and len(expected) == 487
    targets = {case['name'] for case in cases}
    assert all(row == expected_by_name[name] for name, row in old_by_name.items() if name in baseline_names and name not in targets)
    for case in cases:
        case['expected_home_row'] = expected_by_name[case['name']]
        case['expected_home_row_sha256'] = digest(case['expected_home_row'])
    diagnosis = {'school': 'cmu', 'author': AUTHOR, 'inventory_binding': binding(inventory_path),
                 'previous_approved41_binding': binding(previous_path),
                 'source_only_no_mutation_approval': True,
                 'positive_fixed50_source_facts_binding': binding(args.positive_source_facts),
                 'preexisting_exclusion_projection': excluded_projection,
                 'complete_bounded_primary_source_class_inventory': {'MLD_affiliate': mld_cases,
                                                                      'thesis_or_adviser_metadata': thesis_cases},
                 'counts': {'all_bounded_cases': 155, 'MLD_affiliate': 7, 'thesis_or_adviser_metadata': 148,
                            'new_definite_unit_repairs': 3, 'fixed50_positive_basis_repairs': len(new_facts) - 3},
                 'new_source_facts': new_facts, 'original_source_receipts': list(receipts.values()),
                 'limits': 'No new network or source-family expansion. All155 existing inventory contexts classified; old metadata receipts reused only by exact binding. This is not affirmative verification of148 professor primaries or all495 homes. Unavailable/weak alternatives are not absence or new wrong-home findings.'}
    render_doc = {'school': 'cmu', 'author': AUTHOR, 'rows': expected,
                  'counts': {'before_historical_home_rows': 495, 'after': 487, 'home_repairs': len(cases), 'secondary_only': 0,
                             'preexisting_excluded_nonPI_projection': 8, 'unaffected_exact': 487 - len(cases)},
                  'preexisting_exclusion_projection': excluded_projection,
                  'actual_current_generator_reproduced_baseline_and_all_postimages': True,
                  'scientific_inputs_written': False}
    for path in [args.out, args.render_out, args.diagnosis_out]:
        assert not path.exists(), path
    args.diagnosis_out.write_text(json.dumps(diagnosis, ensure_ascii=False, indent=2) + '\n')
    args.render_out.write_text(json.dumps(render_doc, ensure_ascii=False, indent=2) + '\n')
    proposal = {'schema_version': 1, 'school': 'cmu', 'author': AUTHOR,
                'decision': 'proposed_not_applied_requires_distinct_reviewer',
                'source_fact_binding': binding(args.diagnosis_out),
                'completed_fixed_home50_binding': binding(args.audit_report),
                'positive_fixed50_source_facts_binding': binding(args.positive_source_facts),
                'preexisting_exclusion_projection': excluded_projection,
                'input_bindings': {name: binding(path) for name, path in [
                    ('home_rows', homes_path), ('census', census_path), ('pis', pis_path),
                    ('home_decisions', decisions_path), ('home_rules', rules_path)]},
                'census_additions_binding': binding(additions_path) if additions_path.exists() else None,
                'census_overrides_object_sha256': digest(overrides),
                'charter_binding': binding(root / 'schools/cmu.toml'),
                'generator_source_bindings': [binding(root / path) for path in ['tools/home_departments_released.py', 'tools/home_departments_school.py', 'reports/schools/cmu-stage06-20261220/prepare-exact-home-repairs.py', 'reports/schools/cmu-stage06-20261220/prepare-home-followup-repairs.py']],
                'cases': cases, 'counts': render_doc['counts'],
                'store_operations': [{'case_id': case['id'], 'layer': case['store_layer'],
                    'container': case['store_container'], 'entry_key': case['store_entry_key'],
                    'supersede': case['supersede_evidence_id'], 'record': case['after_local_decision']}
                    for case in cases],
                'expected_homes_canonical_sha256': digest(expected),
                'private_actual_generator_render_binding': binding(args.render_out),
                'required_charter_home_label_additions_before_build': [],
                'mutation_policy': 'Only the exact enumerated local home decisions after separate reviewer approval. No changes to other home objects, identities, faculty eligibility/rank/periods, students or papers. No scientific application by author.',
                'scientific_inputs_written': False, 'native_written': False,
                'no_new_eligibility_or_exclusion_decision': True}
    args.out.write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'proposal': binding(args.out), 'diagnosis': binding(args.diagnosis_out),
                      'render': binding(args.render_out), 'counts': proposal['counts']}))


if __name__ == '__main__':
    main()
