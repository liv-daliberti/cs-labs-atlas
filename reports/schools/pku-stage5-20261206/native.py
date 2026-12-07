"""Diagnose refreshed PKU privately with exact admitted-fact preservation."""
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O
import school_closeout as C

KEY = 'pku'
ROOT = P.SCRATCH / 'stage5-pku-20261206'
OVERLAY = ROOT / os.environ.get('ATLAS_PKU_OVERLAY', 'protocol-refresh/overlay')
OUT = ROOT / os.environ.get('ATLAS_PKU_NATIVE_RUN', 'native-stock-diagnostic')
OUT.mkdir(exist_ok=True)
assert not (OUT / 'input-seal.json').exists()
SPECS = C.input_specs(KEY)
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
    SPECS[str(P.data(name, KEY))] = dict(content=True)


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in SPECS.items()}


def read(path):
    if path.name.endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as stream:
            return [json.loads(line) for line in stream]
    return json.loads(path.read_text())


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def facts(folder):
    pis = read(folder / 'pis.json')
    students = read(folder / 'students.json')
    papers = read(folder / 'lab_papers.jsonl.gz')
    return {
        'pis': {r['pi'] for r in pis},
        'pi_role_facts': {encoded({k: r.get(k) for k in ('pi', 'personIds', 'rank', 'title', 'departments', 'piBasis', 'lab')}) for r in pis},
        'pi_period_facts': {encoded(dict(pi=r['pi'], period=p)) for r in pis for p in r.get('periods') or []},
        'pi_listing_facts': {encoded(dict(pi=r['pi'], listing=s)) for r in pis for s in r.get('listings') or []},
        'pi_after_move_listing_facts': {encoded(dict(pi=r['pi'], listing=s)) for r in pis for s in r.get('listingsAfterMove') or []},
        'pi_names': {encoded(dict(pi=r['pi'], name=n)) for r in pis for n in r.get('names') or []},
        'pi_anchors': {encoded(dict(pi=r['pi'], kind=k, identifier=v)) for r in pis for k in ('dblp', 'orcid', 'reviewedOpenAlex') for v in r.get(k) or []},
        'student_rows': {encoded(dict(pi=pi, **s)) for pi, members in students.items() for s in members},
        'lab_paper_claims': {encoded({k: r.get(k) for k in ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date')}) for r in papers},
        'lab_paper_edition_identifiers': {encoded(dict(pi=r['pi'], kind=k, identifier=e[k])) for r in papers for e in [r] + (r.get('editions') or []) for k in ('work', 'oa', 'doi') if e.get(k)},
        'student_paper_claims': {encoded(r) for r in read(folder / 'student_papers.jsonl.gz')},
    }


# Every newly added bounded papers explanation must be recognized by the actual
# stock coverage reader, rather than only the looser yield text check.
from types import SimpleNamespace
import pi_coverage as PC
coverage_reasons = read(O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / 'lab-coverage-reasons.json')
coverage_checks = {name: PC.reason_ok(SimpleNamespace(reasons=coverage_reasons), name, ('papers',))
                   for name, row in coverage_reasons.items() if row.get('papers')}
assert coverage_checks and all(coverage_checks.values()), ('Malformed bounded papers evidence', coverage_checks)
previous_private_overlay = ROOT / os.environ.get('ATLAS_PKU_PREVIOUS_POSITIVE_OVERLAY', 'final-bounded-owned-audit-successor/overlay')
previous_private_folder = O.out_part(previous_private_overlay, KEY, 'derived', layout=O.layout_of())
name_preflight = OVERLAY.parent / 'pre-native-name-preservation.json'
assert hashlib.sha256(name_preflight.read_bytes()).hexdigest() == 'a64ee195e655d4e998306564ccaed268e2098e534e18a6bc560ca701044be4f0'
preflight = read(name_preflight)
assert all(c['all_previous_forms_preserved'] and not c['missing'] for c in preflight['checks'])
current_name_pairs = {tuple(pair) for pair in preflight['current_names']}
latest_previous_names = {(p['pi'], n) for p in read(previous_private_folder / 'pis.json') for n in p.get('names') or []}
assert latest_previous_names <= current_name_pairs, ('Latest previous name forms missing before native', sorted(latest_previous_names-current_name_pairs))
before = state()
admitted = facts(ROOT / 'admitted')
private_env = dict(os.environ, CS_ATLAS_CODE=str(OVERLAY), CS_ATLAS_WORK=str(OVERLAY),
                   CS_ATLAS_HIERARCHY=str(OVERLAY / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(OVERLAY / 'school-data'),
                   CS_ATLAS_CENSUS=str(OVERLAY / 'census'), CS_ATLAS_LISTINGS=str(OVERLAY / 'listings'),
                   CS_ATLAS_PERIODS=str(OVERLAY / 'periods'), CS_ATLAS_CAPTURES=str(OVERLAY / 'captures'),
                   CS_ATLAS_SCHOOL_CONFIGS=str(Path(os.environ['CS_ATLAS_TOOLS']).parent / 'schools'),
                   PYTHONPATH=os.environ['CS_ATLAS_TOOLS'])
private_specs = json.loads(subprocess.check_output(
    [sys.executable, '-c', "import json,school_closeout as C;print(json.dumps(C.input_specs('pku')))"],
    env=private_env, text=True))
private_before = {p: dict(s, fingerprint=C.fingerprint(p, s['content'])) for p, s in private_specs.items()}
if os.environ.get('ATLAS_PKU_FINAL_AUDIT_SHA256'):
    audit = O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / 'audit-identity.json'
    assert hashlib.sha256(audit.read_bytes()).hexdigest() == os.environ['ATLAS_PKU_FINAL_AUDIT_SHA256']
seal = dict(school=KEY, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before,
            overlay=str(OVERLAY), started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
            admitted_fact_counts={k: len(v) for k, v in admitted.items()},
            status='Private candidate; source decisions and current independent owned-class audit are separate evidence')
seal['all_private_native_inputs'] = private_before
private_inputs = list(O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()).rglob('*'))
private_inputs += [O.out_part(OVERLAY, KEY, part, layout=O.layout_of()) / name for part, name in
                  [('raw', 'dblp-dump-persons-school.json.gz'), ('derived', 'dblp-ids.json'),
                   ('derived', 'census-faculty.json'), ('work', 'dblp-recovered.jsonl.gz')]]
seal['private_scientific_inputs'] = {str(p.relative_to(OVERLAY)): dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size)
                                    for p in private_inputs if p.is_file()}
(OUT / 'input-seal.json').write_text(json.dumps(seal, indent=2) + '\n')
subprocess.run([sys.executable, '-u', str(Path(os.environ['CS_ATLAS_TOOLS']) / 'pi_hierarchy.py'), KEY], env=private_env, check=True)
check = """import json,sys;from pathlib import Path;import stage_gate as G;g={str(i):G.evaluate('pku',str(i)) for i in range(6)};(Path(sys.argv[1])/'gates.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');print('PRIVATE_PKU_GATES',{k:len(v['items']) for k,v in g.items()},flush=True)"""
subprocess.run([sys.executable, '-c', check, str(OUT)], env=private_env, check=True)
candidate = facts(O.out_part(OVERLAY, KEY, 'derived', layout=O.layout_of()))
comparison = {k: dict(before=len(admitted[k]), after=len(candidate[k]), missing=sorted(admitted[k] - candidate[k]), added=sorted(candidate[k] - admitted[k])) for k in admitted}
# The previous private native failed solely on the missing admitted comma-name.
# Preserve its other measured positive facts too, while restoring that old form.
previous_private = facts(previous_private_folder)
previous_private_comparison = {k: dict(before=len(previous_private[k]), after=len(candidate[k]),
    missing=sorted(previous_private[k] - candidate[k]), added=sorted(candidate[k] - previous_private[k])) for k in previous_private}
name_preflight = OVERLAY.parent / 'pre-native-name-preservation.json'
assert hashlib.sha256(name_preflight.read_bytes()).hexdigest() == 'a64ee195e655d4e998306564ccaed268e2098e534e18a6bc560ca701044be4f0'
assert all(c['all_previous_forms_preserved'] and not c['missing'] for c in read(name_preflight)['checks'])
# New global PI anchors need an actual independent positive source receipt.
# Old admitted anchors remain protected independently by the subset checks.
bindings = read(O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / 'identity-bindings-school.json')
authorized_new_anchors = {}
for name, binding in bindings.items():
    review = binding.get('independent_identity_review') or {}
    if review.get('verdict') != 'PASS' or not review.get('reviewer') or review.get('reviewer') == review.get('prepared_by'):
        continue
    receipt_path = Path(os.environ['CS_ATLAS_TOOLS']).parent / review['receipt']
    assert hashlib.sha256(receipt_path.read_bytes()).hexdigest() == review['receipt_sha256'], name
    for pid in binding.get('dblp') or []:
        authorized_new_anchors[encoded(dict(pi=name, kind='dblp', identifier=pid))] = review
unreviewed_new_anchors = [a for a in comparison['pi_anchors']['added'] if a not in authorized_new_anchors]
# An empty old observation list is no assertion of absence. Preserve every old
# atomic calendar fact exactly, and allow only the independently reviewed
# additions to that list. Keep full before/after records for transparent review.
calendar_receipt = Path(os.environ['CS_ATLAS_TOOLS']).parent / 'reports' / 'schools' / 'pku-stage5-20261206' / 'eighteen-calendar-independent-source-review.json'
approved = {c['person']: c for c in json.loads(calendar_receipt.read_text())['cases']} if calendar_receipt.exists() else {}
# Pin the sole separately reviewed faculty interval; this permits no other period
# change, inferred rank span, or replacement of any admitted atomic period fact.
source = Path(os.environ['CS_ATLAS_TOOLS']).parent
application_path = source / 'reports/schools/pku-stage5-20261206/bounded-nextbatch-source-application.json'
application = read(application_path)
period_review_meta = application['approved_period_review']
assert period_review_meta['sha256'] == '036369c381ff07d38fd2b13f74ff7d1a8a9df609fa223347d39e1fd30ba38ffb'
period_receipt_path = source / period_review_meta['receipt']
assert hashlib.sha256(period_receipt_path.read_bytes()).hexdigest() == period_review_meta['sha256']
period_review = read(period_receipt_path)
assert period_review['reviewer'] == period_review_meta['reviewer'] != period_review['worker']
assert period_review['verdict'] == period_review_meta['verdict']
assert period_review['person'] == '马宇飞'
assert period_review['approved_scope'] == dict(facultyStart='2020', facultyEnd=None, datePrecision='year',
    ongoingAsOf='2026', asofPrecision='year', rank_scope='School faculty only; no continuous AssistantProfessor rank',
    labStart=None, labEnd=None)
period_sources = read(O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / 'faculty-periods.json')
period_additions = application['approved_new_periods']
assert len(period_additions) == 1 and period_additions[0]['pi'] == '马宇飞'
addition = period_additions[0]
assert addition['source_row'] in period_sources
assert addition['source_row']['independent_review_receipt_sha256'] == period_review_meta['sha256']
assert addition['native_projection'] == dict(id=addition['source_row']['id'], start='2020', end=None, asof='2026',
                                           evidence=addition['source_row']['evidence'])
assert addition['source_row']['evidence'][0]['quote'] == period_review['literal_start_quote']
assert all(e['sha256'] == period_review['source']['sha256'] for e in addition['source_row']['evidence'])
assert hashlib.sha256(Path(period_review['source']['artifact']).read_bytes()).hexdigest() == period_review['source']['sha256']
allowed_period_facts = {encoded(dict(pi=addition['pi'], period=addition['native_projection']))}
assert set(comparison['pi_period_facts']['added']) == allowed_period_facts, 'Unexpected faculty-period additions or missing approved period'
calendar_updates = []
period_updates = []
old_pis = {r['pi']: r for r in read(ROOT / 'admitted' / 'pis.json')}
new_pis = {r['pi']: r for r in read(O.out_part(OVERLAY, KEY, 'derived', layout=O.layout_of()) / 'pis.json')}
for name, old in old_pis.items():
    new = new_pis[name]
    if old.get('listings') != new.get('listings') or old.get('listingsAfterMove') != new.get('listingsAfterMove'):
        assert name in approved and not old.get('listings'), ('Unapproved listing metadata change', name)
        assert old.get('listingsAfterMove') == new.get('listingsAfterMove'), name
        assert all(s['year'] == 2026 and s['sha256'] == approved[name]['original']['sha256']
                   and s['quote'] == approved[name]['literal_named_rank_and_unit_quote'] for s in new['listings']), name
        calendar_updates.append(dict(person=name, before_listings=old.get('listings'), after_listings=new.get('listings'),
                                     independent_review=str(calendar_receipt)))
    if old.get('periods') != new.get('periods'):
        assert name == addition['pi'] and not old.get('periods'), ('Unapproved period metadata change', name)
        assert new.get('periods') == [addition['native_projection']], name
        period_updates.append(dict(person=name, before_periods=old.get('periods'), after_periods=new.get('periods'),
                                   independent_review=str(period_receipt_path), receipt_sha256=period_review_meta['sha256']))
assert len(period_updates) == 1
after = state()
changed = [p for p in before if before[p] != after[p]]
private_changed = [p for p, s in private_before.items() if C.fingerprint(p, s['content']) != s['fingerprint']]
receipt = dict(school=KEY, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_unchanged=not changed,
               changed_canonical_inputs=changed, preservation=comparison,
               previous_private_positive_fact_preservation=previous_private_comparison,
               previous_private_positive_overlay=str(previous_private_overlay),
               stock_bounded_papers_reason_checks=coverage_checks,
               all_previous_private_positive_facts_preserved=not any(v['missing'] for v in previous_private_comparison.values()),
               full_prior_name_preflight_sha256=hashlib.sha256(name_preflight.read_bytes()).hexdigest(),
               latest_previous_name_forms_preserved_before_native=len(latest_previous_names),
               all_private_native_inputs_unchanged=not private_changed, changed_private_native_inputs=private_changed,
               approved_calendar_metadata_updates=calendar_updates,
               approved_faculty_period_updates=period_updates,
               all_admitted_facts_preserved=not any(v['missing'] for v in comparison.values()),
               new_anchor_authorization=dict(unreviewed=unreviewed_new_anchors,
                                             authorized={a: authorized_new_anchors[a] for a in comparison['pi_anchors']['added'] if a in authorized_new_anchors}),
               finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(OUT / 'preservation.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
assert not changed, changed
assert not private_changed, private_changed
assert receipt['all_admitted_facts_preserved'], 'Inspect exact missing facts before considering candidate'
assert receipt['all_previous_private_positive_facts_preserved'], 'Inspect exact missing prior private positive facts before considering candidate'
assert not unreviewed_new_anchors, 'Inspect exact new PI anchors and obtain primary independent review before considering candidate'
package = OUT / 'package'
package.mkdir()
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
    shutil.copy2(O.out_part(OVERLAY, KEY, 'derived', layout=O.layout_of()) / name, package / name)
print('PKU_PRIVATE_NATIVE_FINISHED', {k: (v['before'], v['after']) for k, v in comparison.items()}, flush=True)
