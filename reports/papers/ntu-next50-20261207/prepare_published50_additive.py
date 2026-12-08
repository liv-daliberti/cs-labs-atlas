"""Project exactly fifty independently reviewed native witnesses additively."""
import collections
import copy
import csv
import datetime
import gzip
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import lab_paper_copies as C
import overlay_root as O
import schema_check

B = P.SCRATCH / 'ntu-next50-20261207'
N = P.SCRATCH / 'stage5-ntu-20261206/unit-history10-native'
D = O.out_part(N / 'overlay', 'ntu', 'derived', layout='school')
OUT = B / 'publication50-additive'
R = P.ROOT / 'reports/papers/ntu-next50-20261207/additive'
OUT.mkdir(exist_ok=True)
R.mkdir(parents=True, exist_ok=True)
STEMS = ['pis', 'students', 'lab_papers', 'student_papers', 'report', 'copies']
NAMES = [s + ('.jsonl.gz' if s.endswith('papers') else '.json') for s in STEMS]
SOURCE = 'a54c411e9f13943c3124f7de9219d1f32d9b49ef'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    if str(p).endswith('.jsonl.gz'):
        with gzip.open(p, 'rt') as h:
            return [json.loads(line) for line in h if line.strip()]
    return json.loads(Path(p).read_text())


def save(p, v):
    if str(p).endswith('.jsonl.gz'):
        with P.gzip_text(p) as h:
            for row in v:
                h.write(json.dumps(row, ensure_ascii=False) + '\n')
    else:
        Path(p).write_text(json.dumps(v, ensure_ascii=False, indent=1) + '\n')


def semantic(v):
    return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


manifest = B / 'preflight-c/final-candidate-selection.json'
assert sha(manifest) == '8fe1660a0f69b24b933d5f7e734026bf153789535b488b896557decf8dd2fd75'
selection = read(manifest)
artifacts = {str(manifest): sha(manifest)}
for ref in selection['linked_inputs_and_receipts'].values():
    if isinstance(ref, dict) and ref.get('path') and ref.get('sha256'):
        assert sha(ref['path']) == ref['sha256'], ref['path']
        artifacts[ref['path']] = ref['sha256']
for entry in selection['selection']:
    for ref in entry['review_receipts']:
        assert sha(ref['path']) == ref['sha256']
        artifacts[ref['path']] = ref['sha256']
receipt = read(N / 'output-receipt.json')
seal = read(N / 'input-seal.json')
assert receipt['code_commit'] == seal['code_commit'] == SOURCE
assert receipt['canonical_unchanged'] and not receipt['changed_inputs']
for name, record in receipt['outputs'].items():
    assert sha(D / name) == record['sha256'], name
for path in [N / 'input-seal.json', N / 'output-receipt.json', N / 'gates.json', N / 'preservation.json']:
    if path.exists():
        artifacts[str(path)] = sha(path)
pre = read(B / 'published-preimages.json')
for record in pre.values():
    assert sha(record['path']) == record['sha256'], ('canonical changed', record['path'])
old = {name: read(record['path']) for name, record in pre.items()}
native_pis = {p['pi']: p for p in read(D / 'pis.json')}
old_pis = {p['pi']: p for p in old['pis.json']}
assert native_pis.keys() == old_pis.keys() and len(old_pis) == 440
native_rows = {(r['pi'], r['work'] or r['oa']): r for r in read(D / 'lab_papers.jsonl.gz')}
selected = {s['pi']: s for s in selection['selection']}
assert len(selected) == 50
added = []
appointments = []
holds = []
retired_bindings = []
pis = copy.deepcopy(old['pis.json'])
pis_by = {p['pi']: p for p in pis}
for name, entry in selected.items():
    assert old_pis[name]['counts']['labPapers'] == 0
    row = native_rows[name, entry['exact_witness_selector']['work']]
    assert row == entry['native6_original_row'], name
    assert semantic(row) == entry['native6_original_row_sha256'], name
    assert row['identity'] and row['authorship'] and row['appointment']
    assert 2016 <= row['year'] <= 2026
    assert all(old_pis[name].get(field) == entry['hard_exclusions_snapshot_unchanged'][field]
               for field in entry['hard_exclusions_snapshot_unchanged'])
    pi = pis_by[name]
    app = row['appointment']
    if 'listing' in app:
        fact = app['listing']
        assert fact in native_pis[name]['listings'], (name, fact)
        if fact not in pi['listings']:
            pi['listings'].append(copy.deepcopy(fact))
            appointments.append(dict(pi=name, field='listings', fact=fact))
    else:
        assert set(app) == {'periodId'}
        facts = [f for f in native_pis[name]['periods'] if f['id'] == app['periodId']]
        assert len(facts) == 1
        fact = facts[0]
        prior = [f for f in pi.get('periods', []) if f['id'] == fact['id']]
        assert not prior or prior == [fact]
        if not prior:
            pi.setdefault('periods', []).append(copy.deepcopy(fact))
            appointments.append(dict(pi=name, field='periods', fact=fact))
    # Retire a generic pre-research hold only for this proven exact work.
    # No global identifier/alias assignment is copied from the broader build.
    if pi.get('identityHold'):
        assert pi['identityHold']['status'] == 'reviewed_no_identity'
        holds.append(dict(pi=name, original=pi.pop('identityHold'),
                          disposition='superseded_for_this_exact_reviewed_work_only',
                          work=row['work'] or row['oa'], review_receipts=entry['review_receipts']))
    if name == 'Peng SONG':
        binding_path = O.out_part(N / 'overlay', 'ntu', 'reviewed', layout='school') / 'identity-bindings-school.json'
        binding = read(binding_path)[name]
        assert not binding['dblp'] and binding['retired_dblp_binding_review']
        assert pi['dblp'] in [[], ['https://dblp.org/pid/58/3960-1']] and pi['dblpPids'] in [[], ['58/3960-1']]
        artifacts[str(binding_path)] = sha(binding_path)
        retired_bindings.append(dict(pi=name, old_dblp=pi['dblp'], old_dblpPids=pi['dblpPids'],
                                     reviewed_disposition=binding['retired_dblp_binding_review'],
                                     reason=binding['why_dblp']))
        pi['dblp'] = []
        pi['dblpPids'] = []
    pi['counts']['labPapers'] = 1
    added.append(copy.deepcopy(row))

removed = []
rows = old['lab_papers.jsonl.gz'] + added
assert len({(r['pi'], r['work'] or r['oa']) for r in rows}) == len(rows)
counts = collections.Counter(r['pi'] for r in rows)
assert len(rows) == 17197 and len(added) == 50
assert sum(bool(counts[p]) for p in old_pis) == 350
for name, pi in pis_by.items():
    assert pi['counts']['labPapers'] == counts[name]
    if name not in selected:
        assert pi == old_pis[name], name
    else:
        allowed = {'counts', 'listings', 'periods', 'identityHold'}
        if name == 'Peng SONG':
            allowed.update({'dblp', 'dblpPids'})
        assert set(k for k in pi.keys() | old_pis[name].keys() if pi.get(k) != old_pis[name].get(k)) <= allowed

report = copy.deepcopy(old['report.json'])
rc = report['counts']
rc.update(lab_papers=len(rows), lab_papers_new=sum(not r.get('work') for r in rows),
          lab_papers_in_collection=sum(bool(r.get('work')) for r in rows),
          pis_with_lab_papers=sum(bool(counts[p]) for p in old_pis),
          lab_papers_by_period=sum('periodId' in r['appointment'] for r in rows),
          lab_papers_by_listing=sum('listing' in r['appointment'] for r in rows),
          pis_with_reviewed_identity_hold=sum(bool(p.get('identityHold')) for p in pis))
for k in list(rc):
    if k.startswith('identity:'):
        del rc[k]
rc.update({'identity:' + k: v for k, v in collections.Counter(r['identity'] for r in rows).items()})
report['pisWithoutPapers'] = sorted(p for p in old_pis if not counts[p])
stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
report['builtAt'] = stamp
proof = dict(status='prepared_exact50_additions_only_six_older_corrections_pending_separate_approval', at_utc=stamp,
             labs_recovered=50, added_paper_links=50, added_student_paper_links=0,
             before_zero=140, after_zero=90, papers_before=17147, papers_after=len(rows),
             total_pi_labs=440, before_paper_labs=300, after_paper_labs=350,
             published_baseline_empty=140, prior_unpublished_recoveries_excluded_from_this_release=4,
             native_code_commit=SOURCE, native_job=32775609,
             immutable_published_preimages=pre, native_source_hashes=receipt['outputs'],
             selection_manifest=dict(path=str(manifest), sha256=sha(manifest)),
             source_artifacts=artifacts, appointment_additions=appointments,
             superseded_generic_holds=holds,
             all_other_original_paper_rows_preserved=True, source_corrected_prior_rows=removed, prior_source_corrections=0, original_student_paper_rows_preserved=True,
             students_preserved=True, all_other_non_target_pi_records_preserved=True, corrected_non_target_pi_counts=[],
             no_new_global_identifiers_or_aliases=True, protected_exclusions_preserved=True,
             source_rejected_legacy_bindings_retired=retired_bindings,
             scope='Exactly50 reviewed primary native rows for previously empty labs. All original paper rows, memberships and non-targetPI records are preserved. Six separately source-reviewed older correction proposals remain unchanged pending explicit owner approval required by automatic approval review. This package implements only the authorized50 new recoveries, and does not certify or newly endorse the six retained older relationships. Private native10 has unresolved old-row losses and stale school audits; it is NOT promoted wholesale and no full-school certification is claimed. Legacy diagnostic counters not recounted retain former values.')
save(B / 'publication50-additive-native-provenance.json', proof)
report['provenance']['inputs'][str(B / 'publication50-additive-native-provenance.json')] = dict(sha256=sha(B / 'publication50-additive-native-provenance.json'), bytes=(B / 'publication50-additive-native-provenance.json').stat().st_size, modified=stamp)
for name, value in [('pis.json', pis), ('students.json', old['students.json']),
                    ('lab_papers.jsonl.gz', rows), ('student_papers.jsonl.gz', old['student_papers.jsonl.gz']),
                    ('report.json', report)]:
    save(OUT / name, value)
save(B / 'publication50-additive-new-paper-links.jsonl.gz', added)
get, put = P.data, P.data_w
P.data = lambda name, school=None, *a, **kw: B / 'publication50-additive-new-paper-links.jsonl.gz' if name == 'lab_papers.jsonl.gz' else B / 'absent-ledger.jsonl.gz' if name == 'unavailable.jsonl.gz' else get(name, school, *a, **kw)
P.data_w = lambda name, school=None, *a, **kw: B / 'publication50-additive-new-copies.json' if name == 'copies.json' else put(name, school, *a, **kw)
try:
    C.run('ntu')
finally:
    P.data, P.data_w = get, put
new_copies = read(B / 'publication50-additive-new-copies.json')
cp = dict(new_copies['papers'])
cp.update(old['copies.json']['papers'])
assert all(cp[k] == v for k, v in old['copies.json']['papers'].items())
summary = {k: v for k, v in old['copies.json']['summary'].items() if k in ['school', 'counted_at', 'ledger_built_at']}
cc = collections.Counter()
for record in cp.values():
    status = record['status']
    cc['local' if status in C.LOCAL else status] += 1
    if status == 'needs_access_review':
        cc['access_cause:' + str(record.get('access_cause'))] += 1
    if status not in C.LOCAL and record.get('unavailable_reason'):
        cc['unavailable:' + record['unavailable_reason']] += 1
summary.update(cc, lab_papers=len(cp), local_share=round(cc['local'] / max(1, len(cp)), 3))
save(OUT / 'copies.json', dict(summary=summary, papers=cp))
for stem, name in zip(STEMS, NAMES):
    errors = schema_check.validate_file(OUT / name, read(P.CODE / 'schemas' / (stem + '.schema.json')))
    assert not errors, (name, errors[:5])
proof.update(schemas_passed=6, copies_preserved=len(old['copies.json']['papers']),
             new_copy_records=len(cp) - len(old['copies.json']['papers']))
save(B / 'publication50-additive-validation.json', proof)
save(R / 'publication50-additive-validation.json', proof)
outputs = {n: dict(path=str(OUT / n), sha256=sha(OUT / n)) for n in NAMES}
save(B / 'publication50-additive-file-manifest.json', dict(outputs=outputs, immutable_published_baseline=pre, source_artifacts=artifacts, native_code_commit=SOURCE,
                                                reviewed_inputs={n: r['fingerprint']['sha256'] for n, r in seal['reviewed_patches'].items()}, canonical_writes=False))
save(R / 'final-selection.json', [dict(pi=r['pi'], before=0, after=1, work=r['work'] or r['oa'], doi=r['doi'], title=r['title'], year=r['year'], identity=r['identity'], appointment=r['appointment']) for r in added])
with (R / 'papers-added.csv').open('w') as handle:
    writer = csv.DictWriter(handle, fieldnames=['pi', 'work', 'doi', 'title', 'year', 'identity'])
    writer.writeheader()
    for r in read(R / 'final-selection.json'):
        writer.writerow({k: r[k] for k in writer.fieldnames})
save(R / 'superseded-generic-holds.json', holds)
save(R / 'retired-legacy-binding.json', retired_bindings)
save(R / 'appointment-additions.json', appointments)
save(R / 'source-corrected-prior-rows.json', removed)
print(json.dumps({k: proof[k] for k in ['labs_recovered', 'added_paper_links', 'before_zero', 'after_zero', 'schemas_passed']}), flush=True)
