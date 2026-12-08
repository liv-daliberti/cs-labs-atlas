"""Bounded NTU publication: fifty witnesses, six approved relationship removals."""
import collections
import copy
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import lab_paper_copies as C
import overlay_root as O
import schema_check
from pihier import papers

B = P.SCRATCH / 'ntu-target40-20261208'
SITE = P.ROOT / 'site-worktrees/site-top45-20261207/.sites-checkout'
R = P.ROOT / 'reports/papers/ntu-target40-20261208'
R.mkdir(parents=True, exist_ok=True)
FILES = ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json', 'copies.json']
PACKETS = {
    'carryover-a10/source-facts-review.json': '54720a5dcd0d7bf4e1985d260bcf5858ae19a6a677f34e6eaf73cd864dc6adec',
    'carryover-c/source-facts-review.json': 'c79330a3c0d36668a44fbd44a4d08151c2f2c161867be13cf8ac4c5086447668',
    'carryover-c10/source-facts-review.json': 'f119469b6ebf895f3237991dd16832d10a7568c893a08bf8cc02c254c36dd59b',
}
REMOVALS = {
    ('Lu Shijian', 'https://openalex.org/W2613030841'),
    ('Lu Shijian', 'https://openalex.org/W2614453579'),
    ('Guan Cuntai', 'https://openalex.org/W2344196261'),
    ('Zhang Hanwang', 'https://openalex.org/W2808543292'),
    ('Li Mo', 'https://openalex.org/W2887259824'),
    ('Cai Jianfei', 'https://openalex.org/W3009499121'),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    if str(path).endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as handle:
            return [json.loads(line) for line in handle if line.strip()]
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if str(path).endswith('.jsonl.gz'):
        with P.gzip_text(path) as handle:
            for row in value:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
    else:
        path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')


def selector(row):
    return row['pi'], row.get('oa') or row['work']


baseline_refs = read(B / 'canonical-preimages.json')
for ref in baseline_refs.values():
    assert sha(ref['canonical_path']) == sha(ref['snapshot']) == ref['sha256']
base = {n: read(baseline_refs[n]['snapshot']) for n in FILES}
current_rows = {selector(r): r for r in base['lab_papers.jsonl.gz']}
current_pis = {p['pi']: p for p in base['pis.json']}
assert len(current_pis) == 440 and sum(p['counts']['labPapers'] > 0 for p in current_pis.values()) == 396
carry = []
holds = []
for rel, expected in PACKETS.items():
    assert sha(B / rel) == expected
    for case in read(B / rel)['cases']:
        if not case['decision'].startswith('approve_'):
            holds.append(case)
            continue
        assert len(case['approved_work_ids']) == 1
        work = case['approved_work_ids'][0]
        row = current_rows[case['pi'], work]
        if 'exact_canonical_row' in case:
            assert row == case['exact_canonical_row']
        for field in ['notOpenAlex', 'mixedOpenAlex', 'blockedClusters']:
            assert not current_pis[case['pi']].get(field)
        carry.append(dict(pi=case['pi'], work=work, row=row,
                          review=dict(path=str(B / rel), sha256=expected), source='reviewed_canonical_carryover'))
assert len(carry) == 45 and len(holds) == 1 and holds[0]['pi'] == 'DING Jiatao'
jordan_delta = B / 'review-a-target40/jordan-source-pointer-delta.json'
assert sha(jordan_delta) == '677367712298b2b8425fb135a2cc928a8b016e897c9aa98f9fdab3fca4d72db1'
delta = read(jordan_delta)
assert sha(delta['source_original']['path']) == delta['approved_listing']['sha256']
entry = next(s for s in carry if s['pi'] == delta['pi'])
assert entry['work'] == delta['work_id']
replacement = delta['approved_public_witness_row']
assert entry['row']['appointment'] == delta['old_appointment']
assert {k: v for k, v in replacement.items() if k != 'appointment'} == {k: v for k, v in entry['row'].items() if k != 'appointment'}
# The unchanged normal rows_from_hits rule matches a listing to same_year(date).
# Only the faculty citation changes; no date, identity, rank or interval changes.
assert papers.same_year(replacement['date']) == delta['approved_listing']['year'] == 2026
assert replacement['appointment'] == dict(listing=delta['approved_listing'])
entry.update(row=replacement, supplemental_listing=delta['approved_listing'],
             source_pointer_delta=dict(path=str(jordan_delta), sha256=sha(jordan_delta),
                                       unchanged_native_original_row=entry['row'], normal_same_year_check=True))
native_dir = B / 'native-final-five'
receipt = read(native_dir / 'output-receipt.json')
assert receipt['canonical_unchanged'] and not receipt['changed_inputs']
D = O.out_part(native_dir / 'overlay', 'ntu', 'derived', layout='school')
for name, ref in receipt['outputs'].items():
    assert sha(D / name) == ref['sha256']
native_pis = {p['pi']: p for p in read(D / 'pis.json')}
native_rows = {selector(r): r for r in read(D / 'lab_papers.jsonl.gz')}
plan = read(B / 'materialization-final-five.json')
material_review = B / 'sources-b/materialization-final-five-review.json'
assert sha(material_review) == 'cc82fcc2ca001565b362f1fb8a9f5fa0d4d9d558d7b0e8618976bc585135b75d'
assert read(material_review)['status'] == 'approve_private_final_five_inputs_for_fresh_native_only'
assert read(material_review)['materialization']['sha256'] == sha(B / 'materialization-final-five.json')
fresh = []
for case in plan['changes']:
    name, work = case['pi'], case['work']
    assert current_pis[name]['counts']['labPapers'] == 0
    row = native_rows[name, work]
    assert row['authorship']['author_id'] == case['author_id']
    assert row['doi'].lower() == case['doi'].removeprefix('https://doi.org/').lower()
    assert row['year'] == case['year'] and row['date'] == case['date']
    assert row['identity'] and row['appointment'] and row['authorship']['school_via']
    assert row['type'] == case['type']
    assert not any(current_pis[name].get(f) for f in ['notOpenAlex', 'mixedOpenAlex', 'blockedClusters'])
    fresh.append(dict(pi=name, work=work, row=row, source='fresh_normal_native_build',
                      review=case['exact_binding']['openalex_review']['independent_source_review']))
assert len(fresh) == 5
selection = carry + fresh
assert len({s['pi'] for s in selection}) == 50

prior = read(B / 'published-v75-config.json')
parent_manifest = SITE / prior['inputManifest']
assert sha(parent_manifest) == prior['inputManifestSha256']
parent = parent_manifest.parent
public = {n: read(parent / 'hierarchy/ntu' / n) for n in FILES if n != 'copies.json'}  # route-ok: immutable website flat export
public['copies.json'] = read(parent / 'copies/ntu.json')
assert sum(bool(p['counts']['labPapers']) for p in public['pis.json']) == 350
assert len(public['lab_papers.jsonl.gz']) == 17197


def project(old, chosen, *, label, remove=frozenset()):
    out = B / label
    assert not out.exists(), out
    pis = copy.deepcopy(old['pis.json'])
    by_name = {p['pi']: p for p in pis}
    selected_names = {s['pi'] for s in chosen}
    superseded = []
    appointments = []
    for entry in chosen:
        name, row = entry['pi'], entry['row']
        pi = by_name[name]
        assert not pi['counts']['labPapers'], name
        source_pi = copy.deepcopy(native_pis[name] if entry['source'] == 'fresh_normal_native_build' else current_pis[name])
        if entry.get('supplemental_listing'):
            source_pi['listings'].insert(0, entry['supplemental_listing'])
        for field in ['notOpenAlex', 'mixedOpenAlex', 'blockedClusters']:
            assert pi.get(field, []) == source_pi.get(field, []), (name, field)
        appointment = row['appointment']
        field = 'listings' if 'listing' in appointment else 'periods'
        facts = [appointment['listing']] if field == 'listings' else [f for f in source_pi['periods'] if f['id'] == appointment['periodId']]
        assert len(facts) == 1 and facts[0] in source_pi[field]
        if facts[0] not in pi.setdefault(field, []):
            if field == 'periods':
                assert not any(f['id'] == facts[0]['id'] for f in pi[field])
            pi[field].append(copy.deepcopy(facts[0]))
            appointments.append(dict(pi=name, field=field, fact=facts[0]))
        if pi.get('identityHold'):
            assert pi['identityHold']['status'] == 'reviewed_no_identity'
            superseded.append(dict(pi=name, original=pi.pop('identityHold'), exact_work=entry['work'],
                                   disposition='superseded_for_this_exact_work_only', review=entry['review']))
    removed = [r for r in old['lab_papers.jsonl.gz'] if selector(r) in remove]
    assert {selector(r) for r in removed} == set(remove)
    rows = [r for r in old['lab_papers.jsonl.gz'] if selector(r) not in remove] + [copy.deepcopy(s['row']) for s in chosen]
    assert len({selector(r) for r in rows}) == len(rows)
    counts = collections.Counter(r['pi'] for r in rows)
    old_by_name = {p['pi']: p for p in old['pis.json']}
    for name, pi in by_name.items():
        pi['counts']['labPapers'] = counts[name]
        if name not in selected_names and name not in {s[0] for s in remove}:
            assert pi == old_by_name[name]
        if name not in selected_names:
            assert {k: v for k, v in pi.items() if k != 'counts'} == {k: v for k, v in old_by_name[name].items() if k != 'counts'}
    report = copy.deepcopy(old['report.json'])
    rc = report['counts']
    rc.update(lab_papers=len(rows), lab_papers_new=sum(not r.get('work') for r in rows),
              lab_papers_in_collection=sum(bool(r.get('work')) for r in rows),
              pis_with_lab_papers=sum(bool(counts[p]) for p in by_name),
              lab_papers_by_period=sum('periodId' in r['appointment'] for r in rows),
              lab_papers_by_listing=sum('listing' in r['appointment'] for r in rows),
              pis_with_reviewed_identity_hold=sum(bool(p.get('identityHold')) for p in pis))
    for key in list(rc):
        if key.startswith('identity:'):
            del rc[key]
    rc.update({'identity:' + key: val for key, val in collections.Counter(r['identity'] for r in rows).items()})
    report['pisWithoutPapers'] = sorted(p for p in by_name if not counts[p])
    report['builtAt'] = dt.datetime.now(dt.timezone.utc).isoformat()
    for evidence in [B / 'materialization-final-five.json', material_review,
                     native_dir / 'input-seal.json', native_dir / 'output-receipt.json', jordan_delta] + [B / rel for rel in PACKETS]:
        report['provenance']['inputs'][str(evidence)] = dict(sha256=sha(evidence), bytes=evidence.stat().st_size,
                                                           modified=report['builtAt'])
    for name, value in [('pis.json', pis), ('students.json', old['students.json']),
                        ('lab_papers.jsonl.gz', rows), ('student_papers.jsonl.gz', old['student_papers.jsonl.gz']), ('report.json', report)]:
        save(out / name, value)
    # Compute copy decisions for only new rows; retain every existing decision.
    save(B / (label + '-new-links.jsonl.gz'), [s['row'] for s in chosen])
    get, put = P.data, P.data_w
    P.data = lambda name, school=None, *a, **kw: B / (label + '-new-links.jsonl.gz') if name == 'lab_papers.jsonl.gz' else B / 'absent-ledger.jsonl.gz' if name == 'unavailable.jsonl.gz' else get(name, school, *a, **kw)
    P.data_w = lambda name, school=None, *a, **kw: B / (label + '-new-copies.json') if name == 'copies.json' else put(name, school, *a, **kw)
    try:
        C.run('ntu')
    finally:
        P.data, P.data_w = get, put
    cp = dict(read(B / (label + '-new-copies.json'))['papers'])
    cp.update(old['copies.json']['papers'])
    cc = collections.Counter()
    for record in cp.values():
        status = record['status']
        cc['local' if status in C.LOCAL else status] += 1
        if status == 'needs_access_review':
            cc['access_cause:' + str(record.get('access_cause'))] += 1
        if status not in C.LOCAL and record.get('unavailable_reason'):
            cc['unavailable:' + record['unavailable_reason']] += 1
    summary = {k: v for k, v in old['copies.json']['summary'].items() if k in ['school', 'counted_at', 'ledger_built_at']}
    summary.update(cc, lab_papers=len(cp), local_share=round(cc['local'] / max(1, len(cp)), 3))
    save(out / 'copies.json', dict(summary=summary, papers=cp))
    for name in FILES:
        stem = name.split('.')[0]
        errors = schema_check.validate_file(out / name, read(P.CODE / 'schemas' / (stem + '.schema.json')))
        assert not errors, (label, name, errors[:3])
    proof = dict(label=label, recovered=len(chosen), before_empty=sum(not p['counts']['labPapers'] for p in old['pis.json']),
                 after_empty=len(report['pisWithoutPapers']), paper_links=len(rows), removed_relationships=len(removed),
                 original_other_paper_rows_preserved=True, students_preserved=True, student_papers_preserved=True,
                 all_existing_copy_decisions_preserved=True, schemas_passed=6, superseded_generic_holds=superseded,
                 appointment_additions=appointments, outputs={n: dict(path=str(out / n), sha256=sha(out / n)) for n in FILES})
    save(B / (label + '-validation.json'), proof)
    return proof, removed


canonical_proof, _ = project(base, fresh, label='canonical-five')
public_proof, removed = project(public, selection, label='publication50', remove=REMOVALS)
assert canonical_proof['after_empty'] == 39
assert public_proof['after_empty'] == 40 and public_proof['paper_links'] == 17241
assert not any(selector(r) in REMOVALS for r in base['student_papers.jsonl.gz'])
assert not any(selector(r) in REMOVALS for r in public['student_papers.jsonl.gz'])
summary = dict(status='bounded_projection_validated_not_yet_installed_or_published', canonical=canonical_proof,
               public=public_proof, selected_labs=50, carryover_witnesses=45, new_native_witnesses=5,
               six_corrections_owner_approval='D-0128 / NTU-SIX-CORRECTIONS-1208', native=receipt,
               source_reviews={str(B / k): v for k, v in PACKETS.items()}, held=[dict(pi=h['pi'], reason=h.get('reason')) for h in holds],
               public_only_faculty_source_pointer_delta=dict(path=str(jordan_delta), sha256=sha(jordan_delta),
                                                              original_canonical_row_preserved=True, same_year_eligibility_unchanged=True),
               known_source_variant_hold=dict(pi='GLUZA, Marek', initial_native_job=32780789,
                                               reason='Older same-work sweep variant has null author ID and 2025 date; normal pipeline suppresses the newer 2026 pi-works variant. Source evidence retained, no rule change or paper admission.'),
               scope='Only fifty selected public witnesses, five selected canonical additions and six approved public relationship corrections. Other research rows and all student rows preserved. No full-school certification; broad native output is not promoted wholesale.')
save(B / 'integration-validation.json', summary)
save(R / 'integration-validation.json', summary)
save(R / 'final-selection.json', [dict(pi=s['pi'], work=s['work'], source=s['source'], review=s['review'], row=s['row'],
                                      **({'source_pointer_delta': s['source_pointer_delta']} if s.get('source_pointer_delta') else {})) for s in selection])
save(R / 'six-corrected-relationships.json', removed)
save(R / 'source-review-pins.json', summary['source_reviews'])
save(R / 'remaining-public-empty-labs.json', sorted(p['pi'] for p in public['pis.json']
                                                   if p['pi'] not in {s['pi'] for s in selection} and not p['counts']['labPapers']))
print(json.dumps(dict(canonical_empty=39, public_empty=40, recovered=50, corrections=6, schemas_passed=12)), flush=True)
