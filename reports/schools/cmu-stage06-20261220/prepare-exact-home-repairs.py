"""Prepare, never apply, the bounded CMU home repair and private rendering."""
import argparse
import copy
import hashlib
import json
import re
import sqlite3
import zlib
import gzip
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib

import atlas_paths as P
import census_overrides as CO
import evidence_store as E
import home_departments_released as H
import school_config as S
from cs_related_school import census_rows
from home_departments_school import apply_reviewed_homes, seed_reviewed_native_homes
import schema_check
from bs4 import BeautifulSoup

AUTHOR = 'codex-epfl-v2-recall-review-20261220'
FACT_SHA = '6f391f9c837296d83436bb6ceda002b270040466fb220c17aff6a6de5ac20a6e'
MULTI_OWNED = {
    'Nicholas Boffi': ['MLD', 'Mathematical Sciences'],
    'Cosma Shalizi': ['Statistics & Data Science', 'MLD'],
    'Gabe Gomes': ['Chemistry', 'ChemE'],
    'Byron Yu': ['ECE', 'Biomedical Engineering'],
}
MULTI_OFFICIAL = {'Sarah Cen': ['ECE', 'EPP'],
                  'Marcel Bruchez': ['Biological Sciences', 'Chemistry']}
SUPERSEDED = {'Nicholas Boffi': 'CSD', 'Cosma Shalizi': 'S3D',
              'Jonathan Francis': 'LTI'}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def file_binding(path):
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def read(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def original_metadata(sha, stores, cache):
    if sha in cache:
        return cache[sha]
    for path in stores:
        with sqlite3.connect('file:' + str(path) + '?mode=ro', uri=True) as db:
            db.row_factory = sqlite3.Row
            for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', table):
                    continue
                cols = [r[1] for r in db.execute('PRAGMA table_info(' + table + ')')]
                if 'sha256' not in cols:
                    continue
                for row in db.execute('SELECT * FROM ' + table + ' WHERE sha256=?', (sha,)):
                    for field in ('content', 'raw_zlib', 'body'):
                        blob = dict(row).get(field)
                        if blob is None:
                            continue
                        blob = blob.encode() if isinstance(blob, str) else bytes(blob)
                        choices = [('raw', blob)]
                        for encoding, decode in [('zlib', zlib.decompress), ('gzip', gzip.decompress)]:
                            try:
                                choices.append((encoding, decode(blob)))
                            except (ValueError, OSError, EOFError, zlib.error):
                                pass
                        for encoding, raw in choices:
                            if hashlib.sha256(raw).hexdigest() != sha:
                                continue
                            assert not raw.lstrip().startswith(b'%PDF'), 'Metadata HTML only'
                            try:
                                text = raw.decode('utf8')
                            except UnicodeDecodeError:
                                text = raw.decode('latin1')
                            soup = BeautifulSoup(text, 'html.parser')
                            for node in soup.select('script,style,noscript'):
                                node.decompose()
                            visible = re.sub(r'\s+', ' ', soup.get_text(' ', strip=True)).strip()
                            receipt = {k: v for k, v in dict(row).items()
                                       if k not in {'content', 'raw_zlib', 'body', 'text', 'blocks_json'}
                                       and not isinstance(v, bytes)}
                            receipt.update(store=str(path), table=table, decoded_from=encoding,
                                           original_sha256_verified=True)
                            cache[sha] = visible, receipt
                            return cache[sha]
    raise ValueError('Missing original source: ' + sha)


def render(census, additions, pis, rules, overrides, decisions, cfg):
    combined = copy.deepcopy(overrides)
    combined.update(copy.deepcopy(decisions))
    rows = H.build(census_rows(census) + census_rows(additions), set(rules.get('centers') or []),
                   list(S.field(cfg, 'census.computing_departments') or []), combined,
                   rules.get('aliases') or {}, tuple(rules.get('staff_center_ranks') or ()),
                   bool(rules.get('drop_courtesy_units')))
    seed_reviewed_native_homes(rows, pis, combined, 'cmu')
    apply_reviewed_homes(rows, combined, lambda unit: unit)
    for row in rows:
        row['school'] = 'cmu'
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--render-out', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    report_dir = Path(__file__).resolve().parent
    facts_path = report_dir / 'independent-homes-source-facts.json'
    assert hashlib.sha256(facts_path.read_bytes()).hexdigest() == FACT_SHA
    facts = read(facts_path)
    reviewed = P.school_part('cmu', 'reviewed', root=root, layout='split')
    decisions_path = reviewed / 'home-department-decisions.json'
    rules_path = reviewed / 'home-department-rules.json'
    homes_path = P.data('home-departments-school.json', 'cmu')
    census_path = P.data('census-faculty.json', 'cmu')
    additions_path = P.data('census-additions.json', 'cmu')
    pis_path = P.data('pis.json', 'cmu')
    decisions, rules = read(decisions_path, {}), read(rules_path, {})
    authoritative = E.rendered('cmu')
    assert authoritative['home-department-decisions.json'] == decisions_path.read_text()
    assert authoritative['home-department-rules.json'] == rules_path.read_text()
    old_rows = read(homes_path)
    census, additions, pis = read(census_path), read(additions_path, []), read(pis_path)
    overrides = CO.section('cmu')
    with (root / 'schools/cmu.toml').open('rb') as handle:
        cfg = tomllib.load(handle)
    baseline = render(census, additions, pis, rules, overrides, decisions, cfg)
    assert len(old_rows) == 496
    baseline_names = {row['name'] for row in baseline}
    omitted = [row for row in old_rows if row['name'] not in baseline_names]
    assert len(omitted) == 1 and omitted[0]['name'] == 'Natasa Miskov-Zivanov'
    assert overrides[omitted[0]['name']].get('exclude') is True
    assert omitted[0]['name'] not in {pi['pi'] for pi in pis}
    retained_old = [row for row in old_rows if row['name'] in baseline_names]
    assert {row['name']: row for row in baseline} == {row['name']: row for row in retained_old}, 'Unexpected generator baseline value difference'
    baseline_order_changed = [row['name'] for row in baseline] != [row['name'] for row in retained_old]
    before_by_name = {row['name']: row for row in old_rows}
    assert len(before_by_name) == 496
    stores = []
    for name, *_ in P.DATA_FILES:
        if name.endswith('captures.sqlite'):
            path = P.data(name, 'cmu')
            if path.exists() and path not in stores:
                stores.append(path)
    cache, receipts, cases = {}, {}, []
    new_decisions = copy.deepcopy(decisions)
    db_path = P.store('cmu') / 'evidence.sqlite'
    with sqlite3.connect('file:' + str(db_path) + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        for kind, collection in [('home_repair', facts['source_repair_facts']),
                                 ('secondary_only', facts['confirmed_secondary_facts'])]:
            for fact in collection:
                name, source = fact['name'], fact['source']
                before = before_by_name[name]
                if kind == 'home_repair':
                    assert before == fact['before'] and digest(before) == fact['before_sha256']
                text, receipt = original_metadata(source['sha256'], stores, cache)
                receipts[source['sha256']] = receipt
                proof = []
                quote_parts = list(source['quote_parts'])
                if name == 'Byron Yu':
                    quote_parts.append('Affiliations Center for the Neural Basis of Cognition Machine Learning Neuroscience Institute Robotics Institute')
                for quote in quote_parts:
                    assert re.sub(r'\s+', ' ', quote).strip() in text, (name, quote)
                    item = {'url': source['url'], 'sha256': source['sha256'], 'quote': quote,
                            'kind': 'academic_unit_appointment_metadata'}
                    if source.get('capture_url'):
                        item['capture_url'] = source['capture_url']
                    proof.append(item)
                previous = copy.deepcopy(decisions.get(name))
                if kind == 'home_repair':
                    units = fact['source_safe_units']
                    after = {'home_department': units['selected_reporting_unit'],
                             'home_department_evidence': proof, 'primary_stated': False,
                             'also_home_departments': units['other_named_or_retained_qualified_units'],
                             'why_home_department': fact['qualification'] + ' This is a source-window academic reporting-unit decision, not an appointment-period, eligibility or formal-primary decision. Other retained qualified associations are not asserted equally ranked.'}
                    if name in MULTI_OWNED:
                        after['home_selection_basis'] = 'first_listed_site'
                        proof[0].update(kind='faculty_owned_site', ordered_departments=MULTI_OWNED[name])
                    elif name in MULTI_OFFICIAL:
                        after['primary_unresolved'] = MULTI_OFFICIAL[name]
                    if name in SUPERSEDED:
                        after.update(superseded_home_department=SUPERSEDED[name],
                                     why_superseded_home_department=fact['qualification'])
                else:
                    after = copy.deepcopy(previous) if previous else {
                        'home_department': before['home_department'],
                        'home_department_evidence': copy.deepcopy(before.get('reviewed_home_evidence')
                                                                  or [before['evidence']]),
                        'primary_stated': before.get('home_basis') == 'primary_stated',
                        'also_home_departments': copy.deepcopy(before.get('also') or []),
                        'why_home_department': before.get('note') or 'Preserve the existing sourced reporting home.'}
                    if not previous and before.get('primary_unresolved'):
                        after['primary_unresolved'] = copy.deepcopy(before['primary_unresolved'])
                    if not previous and before.get('home_selection_basis'):
                        after['home_selection_basis'] = before['home_selection_basis']
                    after['also_home_departments'] = list(dict.fromkeys(
                        list(after.get('also_home_departments') or [])
                        + [unit for unit in fact['literal_units'] if unit != before['home_department']]))
                    for item in proof:
                        if item not in after['home_department_evidence']:
                            after['home_department_evidence'].append(item)
                    after['why_home_department'] += (' Secondary-only addition: ' + fact['qualification']
                                                     + ' Existing reporting unit, primary qualification and first evidence remain unchanged; no new employment year is assigned.')
                records = [dict(row) for row in db.execute(
                    "SELECT e.id,e.container,e.entry_key,e.sub_key,e.record FROM evidence e JOIN layer l ON e.layer_id=l.layer_id WHERE l.name='home-department-decisions.json' AND (e.entry_key=? OR e.sub_key=?)", (name, name))]
                assert len(records) == (1 if previous is not None else 0)
                for record in records:
                    record['record'] = json.loads(record['record'])
                    assert record['record'] == previous
                new_decisions[name] = after
                cases.append({'id': 'home:' + name, 'name': name, 'operation': kind,
                              'before_home_row': before, 'before_home_row_sha256': digest(before),
                              'before_local_decision': previous,
                              'before_local_decision_sha256': digest(previous),
                              'active_store_preimages': records,
                              'after_local_decision': after, 'source_fact_sha256': digest(fact),
                              'source_fact_qualification': fact['qualification'],
                              'supersede_evidence_id': records[0]['id'] if records else None,
                              'store_layer': 'home-department-decisions.json',
                              'store_container': 0, 'store_entry_key': name})
    schema = read(root / 'schemas/home-department-decisions.schema.json')
    errors = schema_check.validate(new_decisions, schema)
    assert not errors, errors
    expected = render(census, additions, pis, rules, overrides, new_decisions, cfg)
    assert len(expected) == 495
    expected_by_name = {row['name']: row for row in expected}
    targets = {case['name'] for case in cases}
    assert len(targets) == 41
    assert all(before_by_name[name] == expected_by_name[name]
               for name in baseline_names if name not in targets)
    for case in cases:
        after = expected_by_name[case['name']]
        case['expected_home_row'] = after
        case['expected_home_row_sha256'] = digest(after)
        if case['operation'] == 'secondary_only':
            for field in ['home_department', 'home_basis', 'status', 'evidence', 'primary_unresolved',
                          'home_selection_basis', 'no_academic_department']:
                assert case['before_home_row'].get(field) == after.get(field), (case['name'], field)
    assert all(new_decisions[name] == decision for name, decision in decisions.items()
               if name not in targets)
    args.render_out.parent.mkdir(parents=True, exist_ok=True)
    assert not args.render_out.exists() and not args.out.exists(), 'Frozen outputs already exist'
    render_doc = {'school': 'cmu', 'author': AUTHOR, 'actual_generator_baseline_exact_for495_retained_rows': True,
                  'preexisting_generator_order_differs_from_historical_file': baseline_order_changed,
                  'baseline_generated_name_order_sha256': digest([row['name'] for row in baseline]),
                  'historical_retained_name_order_sha256': digest([row['name'] for row in retained_old]),
                  'preexisting_excluded_census_row_omitted_by_actual_generator': [{'before_home_row': row, 'existing_census_override': overrides[row['name']], 'no_new_exclusion_decision': True} for row in omitted],
                  'rows': expected, 'counts': {'before_historical_home_rows': 496, 'current_generator_baseline': 495, 'after': 495, 'targets': 41,
                  'home_repairs': 29, 'secondary_only': 12, 'unaffected_exact': 454, 'preexisting_excluded_nonPI_row_omitted': 1},
                  'source_receipts': list(receipts.values()), 'scientific_inputs_written': False}
    args.render_out.write_text(json.dumps(render_doc, ensure_ascii=False, indent=2) + '\n')
    known = {d['name'] for d in cfg.get('departments') or []} | {
        d['name'] for d in cfg.get('affiliated_units') or []} | set(S.field(cfg, 'census.home_units') or {})
    missing = sorted({case['after_local_decision']['home_department'] for case in cases} - known)
    proposal = {'schema_version': 1, 'school': 'cmu', 'author': AUTHOR,
                'decision': 'proposed_not_applied_requires_distinct_reviewer',
                'source_fact_binding': file_binding(facts_path),
                'input_bindings': {name: file_binding(path) for name, path in [
                    ('home_rows', homes_path), ('census', census_path), ('pis', pis_path),
                    ('home_decisions', decisions_path), ('home_rules', rules_path)]},
                'census_additions_binding': file_binding(additions_path) if additions_path.exists() else None,
                'census_overrides_object_sha256': digest(overrides),
                'charter_binding': file_binding(root / 'schools/cmu.toml'),
                'cases': cases, 'counts': render_doc['counts'],
                'preexisting_excluded_census_row_omitted_by_actual_generator': render_doc['preexisting_excluded_census_row_omitted_by_actual_generator'],
                'existing_decision_rows_unchanged': len(decisions) - sum(
                    case['before_local_decision'] is not None for case in cases),
                'store_operations': [{'case_id': case['id'], 'layer': case['store_layer'],
                    'container': case['store_container'], 'entry_key': case['store_entry_key'],
                    'supersede': case['supersede_evidence_id'], 'record': case['after_local_decision']}
                    for case in cases],
                'expected_homes_canonical_sha256': digest(expected),
                'private_actual_generator_render_binding': file_binding(args.render_out),
                'required_charter_home_label_additions_before_build': missing,
                'mutation_policy': 'No scientific application authorized by this proposal or rendering; reviewer exact approval and source-guarded evidence_store.record operations required. Other-school/shared decisions, current PI identities, periods, students and papers stay unchanged. The already excluded nonPI historical home row is retained as disclosed provenance, not a new exclusion.',
                'scientific_inputs_written': False, 'native_written': False,
                'scope_limits': '29 signed repair facts plus12 confirmed secondary facts only; API92/106 backlog is not admitted. Source facts do not affirm every prior home; a new final50 is required after approved regeneration.'}
    args.out.write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'proposal': file_binding(args.out), 'render': file_binding(args.render_out),
                      'counts': proposal['counts'], 'missing_charter_labels': missing}))


if __name__ == '__main__':
    main()
