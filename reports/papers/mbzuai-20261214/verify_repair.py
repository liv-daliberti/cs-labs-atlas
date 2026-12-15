"""Conserve canonical originals and account for every change to the failed batch."""
import gzip
import hashlib
import json
import os
import subprocess
from pathlib import Path

import atlas_paths as P
import stage_gate
from pihier import reviewed_claims

out = Path(os.environ['MBZUAI_REPORT'])
repair = out / 'repair-r2'


def read_rows(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream if line.strip()]


pis = json.loads(P.data('pis.json', 'mbzuai').read_text())
before_pis = json.loads((out / 'before-pis.json').read_text())
assert len(pis) == 109 and {p['pi'] for p in pis} == {p['pi'] for p in before_pis}
by_pi = {p['pi']: p for p in pis}
for pi in before_pis:
    for field in ('person', 'personId', 'id'):
        if field in pi:
            assert pi[field] == by_pi[pi['pi']].get(field), (pi['pi'], field)
students = json.loads(P.data('students.json', 'mbzuai').read_text())
before_students = json.loads((out / 'before-students.json').read_text())
assert all(row in students.get(pi, []) for pi, group in before_students.items() for row in group)
new_student_rows = [(pi, row) for pi, group in students.items() for row in group if row not in before_students.get(pi, [])]
rows = read_rows(P.data('lab_papers.jsonl.gz', 'mbzuai'))
original_canonical = read_rows(out / 'before-lab_papers.jsonl.gz')
assert all(row in rows for row in original_canonical)
original_failed = read_rows(repair / 'original-native-rows.jsonl.gz')
assert hashlib.sha256((repair / 'original-native-rows.jsonl.gz').read_bytes()).hexdigest() == 'b53094f19815b8624b3aed6b0091434d3b2835886dd9a1409cd5cb7ad841c9db'
plan = json.loads(Path(os.environ.get('MBZUAI_REPAIR_PLAN', repair / 'repair-plan.json')).read_text())
if os.environ.get('MBZUAI_REPAIR_PILOT') != '1':
    assert plan['summary']['complete_publisher_class'] and not plan['summary']['diagnostic_pilot']
claims = json.loads(P.data('paper-claim-review.json', 'mbzuai').read_text())['decisions']
dates = json.loads(P.data('publication-date-review.json', 'mbzuai').read_text())['decisions']
date_by_work = {d['match']['oa']: d for d in dates}
new = {(row['pi'], row['oa']): row for row in rows}
removed, unexplained = [], []
for row in original_failed:
    if (row['pi'], row['oa']) in new:
        continue
    reasons = [d['id'] for d in claims if d['pi'] == row['pi'] and d['decision'] in {'hold', 'reject', 'merge'}
               and reviewed_claims.matches(row, d['match'])]
    if row['oa'] in date_by_work:
        reasons.append('publisher date replay followed by ordinary appointment/edition checks')
    entry = dict(pi=row['pi'], oa=row['oa'], doi=row.get('doi'), reasons=reasons)
    (removed if reasons else unexplained).append(entry)
result = dict(pis=len(pis), labs_with_papers=len({r['pi'] for r in rows}), pi_paper_links=len(rows),
              unique_papers=len({r.get('work') or r['oa'] for r in rows}),
              original_canonical_papers_conserved=len(original_canonical), original_student_rows_conserved=True,
              newly_native_corroborated_student_rows=len(new_student_rows),
              new_student_rows_pending_stage6_review=True,
              failed_population_preserved=True, removed_failed_claims=removed, unexplained_removed_claims=unexplained,
              gates={str(stage): stage_gate.evaluate('mbzuai', stage) for stage in range(6)},
              source_class_summary=plan['summary'], paper_accuracy_accepted=False)
result['paper_population_sha256'] = hashlib.sha256(('\n'.join(sorted(json.dumps(r, sort_keys=True, separators=(',', ':'), ensure_ascii=False) for r in rows)) + '\n').encode()).hexdigest()
result['native_hashes'] = {name: hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest()
                           for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'report.json']}
result['reviewed_hashes'] = {name: hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest()
                             for name in ['publication-date-review.json', 'paper-claim-review.json', 'publisher-publications.json',
                                          'identity-bindings-school.json', 'census-overrides-school.json',
                                          'faculty-periods.json', 'lab-websites.json', 'labpage-acceptance.json']}
if P.overlay_main() is None:
    expected = json.loads((repair / 'final-private-verification.json').read_text())
    for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz']:
        assert result['native_hashes'][name] == expected['native_hashes'][name], (name, 'canonical rebuild differs from the verified private package')
    assert result['reviewed_hashes'] == expected['reviewed_hashes']
    assert result['paper_population_sha256'] == expected['paper_population_sha256']
    result['canonical_matches_verified_private_package'] = True
old_audit = json.loads(Path(__file__).with_name('independent-review').joinpath('paper-round1.json').read_text())
critical, unrepaired = [], []
for case in old_audit['cases']:
    if not case['error_weight']:
        continue
    old = case['native_row']
    selector = dict(doi=old['doi']) if case['sample_number'] == 5 else dict(oa=old['oa'])
    matches = [r for r in rows if r['pi'] == old['pi'] and reviewed_claims.matches(r, selector)]
    status = 'held_or_removed_from_native_claims'
    if matches:
        if case['sample_number'] in [10, 16]:
            fixed = all(r['type'] != 'preprint' and r['oa'] != old['oa'] for r in matches)
            status = 'published_edition_leads' if fixed else 'unrepaired_published_edition'
        elif case['sample_number'] == 5:
            fixed = False
            status = 'unrepaired_primary_attribution'
        else:
            editions = [e for r in matches for e in [r] + list(r.get('editions') or []) if e.get('oa') == old['oa']]
            fixed = bool(editions) and all(e.get('date') != old['date'] for e in editions)
            status = 'publication_date_or_precision_repaired' if fixed else 'unrepaired_date'
        if not fixed:
            unrepaired.append(case['sample_number'])
    critical.append(dict(sample_number=case['sample_number'], pi=old['pi'], oa=old['oa'], outcome=status))
result['prior_failed_case_outcomes'] = critical
result['unrepaired_prior_failed_cases'] = unrepaired
acceptance = json.loads(P.data('labpage-acceptance.json', 'mbzuai').read_text())
assert acceptance['papers']['accepted'] is False
assert acceptance['papers']['population_sha256'] == '24c01991492036547be9b1fdaaf255ec84f7732d86394e6185d4c8d6bfcdf344'
prefix = os.environ.get('MBZUAI_REPAIR_RESULT', 'verification')
(repair / (prefix + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
assert all(result['gates'][str(stage)]['gate'] == 'pass' for stage in range(5)), 'Stages 0–4 must pass on the actual repaired package.'
assert not unexplained, 'Account for every removed failed-population claim before canonical adoption.'
if os.environ.get('MBZUAI_REPAIR_PILOT') != '1':
    assert not unrepaired, 'Every concrete failure in the retained independent sample must be repaired or held.'
subprocess.run([str(P.PY), str(P.TOOLS / 'validate.py'), 'mbzuai', '--reviewed', '--json', str(repair / (prefix + '-schema.json'))], check=True)
print(json.dumps({k: result[k] for k in ['pis', 'labs_with_papers', 'pi_paper_links', 'unique_papers', 'paper_population_sha256', 'paper_accuracy_accepted']}), flush=True)
