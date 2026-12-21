"""Freeze eighteen exact home repairs plus the existing exclusion projection."""
import copy
import gzip
import zlib
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
import re
import atlas_paths as P
import census_overrides as CO
import evidence_store as E
import schema_check

D = Path(__file__).resolve().parent
ROOT = D.parents[2]
BASE = P.SCRATCH / 'cmu-stage06-20261220'
AUTHOR = 'codex-epfl-stage06-20261219'


def load(path):
    return json.loads(path.read_text())


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def binding(path):
    return dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


parent_path = D / 'proposed-home-followup-repairs.v1.json'
parent = load(parent_path)
facts_path = D / 'prospective-home487-positive-source-facts.v1.json'
facts = load(facts_path)
assert len(parent['cases']) == 13 and len(facts['repair_source_facts']) == 5
for value in parent['input_bindings'].values():
    assert binding(Path(value['path']))['sha256'] == value['sha256']
common = runpy.run_path(str(D / 'prepare-exact-home-repairs.py'))
original = common['original_metadata']
stores = list(dict.fromkeys(P.data(n, 'cmu') for n, *_ in P.DATA_FILES if n.endswith('captures.sqlite') and P.data(n, 'cmu').exists()))
cache, receipts = {}, {}
rows = load(Path(parent['input_bindings']['home_rows']['path']))
by_name = {r['name']: r for r in rows}
local_path = Path(parent['input_bindings']['home_decisions']['path'])
local = load(local_path)
assert E.rendered('cmu')[local_path.name] == local_path.read_text()
new_local = copy.deepcopy(local)
cases = copy.deepcopy(parent['cases'])
for case in cases:
    new_local[case['name']] = case['after_local_decision']


def proof(source):
    text, receipt = original(source['sha256'], stores, cache)
    receipts[source['sha256']] = receipt
    result = []
    for quote in source['quote_parts']:
        assert re.sub(r'\s+', ' ', quote).strip() in text, quote
        item = dict(url=source['url'], sha256=source['sha256'], quote=quote, kind='academic_faculty_unit_metadata')
        if source.get('capture_url'):
            item['capture_url'] = source['capture_url']
        result.append(item)
    return result


api_receipt = load(BASE / 'homes-original-inventory.json')['directory_api_receipt']
with sqlite3.connect('file:' + api_receipt['store'] + '?mode=ro', uri=True) as api_db:
    api_db.row_factory = sqlite3.Row
    options = []
    for row in api_db.execute('SELECT * FROM ' + api_receipt['table'] + ' WHERE sha256=?', (api_receipt['sha256'],)):
        for field in ['content', 'raw_zlib', 'body']:
            value = dict(row).get(field)
            if value is None:
                continue
            raw = value.encode() if isinstance(value, str) else bytes(value)
            options.append(raw)
            for decode in [gzip.decompress, zlib.decompress]:
                try:
                    options.append(decode(raw))
                except (OSError, EOFError, zlib.error):
                    pass
api_raw = next(value for value in options if hashlib.sha256(value).hexdigest() == api_receipt['sha256'])


def api_proof(fact):
    record = fact.get('additional_official_API_record')
    if not record:
        return []
    match = re.search(r'\{[^{}]*"id"\s*:\s*"' + re.escape(record['id']) + r'"[^{}]*\}', api_raw.decode('utf8'))
    assert match and json.loads(match.group(0))['dept'] == record['dept']
    literal = match.group(0)
    quotes = [re.match(r'.*?"titl"\s*:\s*\[[^\]]*\]', literal).group(0), re.search(r'"dept"\s*:\s*\[[^\]]*\]', literal).group(0)]
    return [dict(url=api_receipt['url'], capture_url=api_receipt.get('capture_url'), sha256=api_receipt['sha256'],
                 quote=q, kind='qualified_faculty_unit_association_only', subject_name=fact['name'],
                 source_record_selector=dict(id=record['id']), source_record_fields=record) for q in quotes]


for fact in facts['repair_source_facts']:
    name = fact['name']
    before = by_name[name]
    assert before == fact['before_home_row'] and digest(before) == fact['before_home_row_sha256']
    sources = fact.get('sources') or [fact['source']]
    evidence = [item for source in sources for item in proof(source)] + api_proof(fact)
    home = fact['suggested_reporting_unit']
    also = [unit for unit in fact['positively_named_unit_associations'] if unit != home]
    after = dict(home_department=home, primary_stated=False, also_home_departments=also,
                 home_department_evidence=evidence,
                 why_home_department=fact['qualification'] + ' This is a source-window reporting choice; no new employment interval, rank, formal primary or equal tenure status is asserted.')
    if name in {'Jeremy Avigad', 'Maria Balcan'}:
        ordered = ['Philosophy', 'Mathematical Sciences'] if name == 'Jeremy Avigad' else ['MLD', 'CSD']
        evidence[0].update(kind='faculty_owned_site', ordered_departments=ordered,
                           subject_name=name, source_order_scope='actual owned appointment/header block')
        after['home_selection_basis'] = 'first_listed_site'
        if name == 'Jeremy Avigad':
            after['superseded_home_department'] = 'CSD'
            after['why_superseded_home_department'] = 'The old directory-host reporting inference is superseded by the actual owned Philosophy/Mathematical Sciences appointment block. Retain the old CSD evidence as provenance, without claiming the absence of any CSD association.'
    elif name == 'Carmel S Majidi':
        after['primary_unresolved'] = list(fact['positively_named_unit_associations'])
    else:
        # These owned blocks positively state an RI professorship. Other retained
        # associations are qualified separately; no formal-primary field survives.
        assert name in {'Henny Admoni', 'Jeff Schneider'}
    previous = copy.deepcopy(local.get(name))
    matches = [r for r in E.find('cmu', 'home-department-decisions.json') if r[3] == name]
    assert len(matches) == (1 if previous else 0)
    if matches:
        assert matches[0][5] == previous
    new_local[name] = after
    cases.append(dict(id='home-followup:' + name, name=name, operation='home_repair',
                      before_home_row=before, before_home_row_sha256=digest(before),
                      before_local_decision=previous, before_local_decision_sha256=digest(previous),
                      active_store_preimages=[dict(id=r[0], container=r[1], entry_key=r[3], sub_key=r[4], record=r[5]) for r in matches],
                      after_local_decision=after, source_fact_sha256=digest(fact),
                      supersede_evidence_id=matches[0][0] if matches else None,
                      store_layer='home-department-decisions.json', store_container=0, store_entry_key=name))
assert len(cases) == 18 and len({c['name'] for c in cases}) == 18
errors = schema_check.validate(new_local, load(ROOT / 'schemas/home-department-decisions.schema.json'))
assert not errors, errors
census = load(Path(parent['input_bindings']['census']['path']))
additions = load(Path(parent['census_additions_binding']['path']))
pis = load(Path(parent['input_bindings']['pis']['path']))
rules = load(Path(parent['input_bindings']['home_rules']['path']))
with (ROOT / 'schools/cmu.toml').open('rb') as handle:
    cfg = common['tomllib'].load(handle)
overrides = CO.section('cmu')
assert digest(overrides) == parent['census_overrides_object_sha256']
expected = common['render'](census, additions, pis, rules, overrides, new_local, cfg)
assert len(expected) == 487
expected_by_name = {r['name']: r for r in expected}
targets = {c['name'] for c in cases}
assert all(row == by_name[name] for name, row in expected_by_name.items() if name not in targets)
for case in cases:
    case['expected_home_row'] = expected_by_name[case['name']]
    case['expected_home_row_sha256'] = digest(case['expected_home_row'])
render_path = BASE / 'home-followup-final18-render.v3.json'
proposal_path = D / 'proposed-home-followup-repairs.v3.json'
assert not render_path.exists() and not proposal_path.exists()
render_doc = dict(school='cmu', author=AUTHOR, rows=expected, counts=dict(before=495, after=487, home_repairs=18, existing_exclusion_projections=8, unaffected_exact=469), original_receipts=list(receipts.values()), scientific_inputs_changed=False)
render_path.write_text(json.dumps(render_doc,indent=2,ensure_ascii=False)+'\n')
result = copy.deepcopy(parent)
result.update(author=AUTHOR, parent_proposal_binding=binding(parent_path), prospective_fixed50_source_facts_binding=binding(facts_path),
              generator_source_bindings=[binding(ROOT / p) for p in ['tools/home_departments_released.py','tools/home_departments_school.py','reports/schools/cmu-stage06-20261220/prepare-exact-home-repairs.py','reports/schools/cmu-stage06-20261220/prepare-final-home-followup.py']],
              cases=cases, counts=render_doc['counts'], expected_homes_canonical_sha256=digest(expected), private_actual_generator_render_binding=binding(render_path),
              store_operations=[dict(case_id=c['id'],layer=c['store_layer'],container=c['store_container'],entry_key=c['store_entry_key'],supersede=c['supersede_evidence_id'],record=c['after_local_decision']) for c in cases])
proposal_path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(proposal=binding(proposal_path), render=binding(render_path), counts=result['counts'])))
