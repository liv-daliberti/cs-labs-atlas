"""Prepare additive SJTU recovery from the completed reviewed native trial.

This writes a private promotion only. All canonical replacements are performed
separately after the source, schema, and preservation receipts are reviewed.
"""
import collections
import copy
import csv
import datetime
import gzip
import hashlib
import json
import subprocess
from pathlib import Path

import atlas_paths as P
import lab_paper_copies as C
import overlay_root as O
import schema_check
from bs4 import BeautifulSoup

B = P.SCRATCH / 'sjtu144-20261207'
SOURCE = P.SCRATCH / 'papers50-easy-20261207'
NATIVE = SOURCE / 'overlay-sjtu-cache-refresh'
OUT = B / 'promotion'
REPORT = P.ROOT / 'reports/papers/sjtu144-20261207'
OUT.mkdir(exist_ok=True)
REPORT.mkdir(parents=True, exist_ok=True)
STEMS = ['pis', 'students', 'lab_papers', 'student_papers', 'report', 'copies']
NAMES = [s + ('.jsonl.gz' if s.endswith('papers') else '.json') for s in STEMS]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    if str(path).endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as handle:
            return [json.loads(line) for line in handle if line.strip()]
    return json.loads(Path(path).read_text())


def save(path, value):
    if str(path).endswith('.jsonl.gz'):
        with P.gzip_text(path) as handle:
            for row in value:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
    else:
        Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n')


def check_quote(evidence):
    path = Path(evidence.get('raw_path') or evidence['original_source_file'])
    assert sha(path) == evidence['sha256'], path
    visible = ' '.join(BeautifulSoup(path.read_text(), 'html.parser').get_text(' ', strip=True).split())
    assert ' '.join(evidence['quote'].split()) in visible, evidence
    return dict(path=str(path), sha256=sha(path), quote=evidence['quote'], url=evidence['url'])


pre = read(SOURCE / 'sjtu-cache-refresh/canonical-preimages.json')
for name, record in pre.items():
    assert sha(record['path']) == record['sha256'], ('canonical_changed', name)
old = {name: read(pre[name]['path']) for name in NAMES}
native = {name: read(O.out_part(NATIVE, 'sjtu', 'derived', layout='school') / name) for name in NAMES if name != 'copies.json'}
oldby = {p['pi']: p for p in old['pis.json']}
newby = {p['pi']: p for p in native['pis.json']}
assert oldby.keys() == newby.keys()
selected = {n for n in oldby if not oldby[n]['counts']['labPapers'] and newby[n]['counts']['labPapers']}
assert len(selected) == 144
review = read(SOURCE / 'independent-sjtu-cache-review.json')
assert review['status'] == 'complete' and not review['issues']
assert review['decision'] == 'approved_additive_existing_binding_cache_restore'
reviewby = {r['pi']: r for r in review['persons']}
assert selected - reviewby.keys() == {'王涛'}
source_checks = {}
for path, digest in review['artifact_sha256'].items():
    assert sha(path) == digest, ('reviewed_source_changed', path)
    source_checks[path] = digest
# The only updated shared review concerns Toronto and cannot alter this trial.
reviewed = read(SOURCE / 'sjtu-cache-refresh/reviewed-hashes.json')
reviewed_current = {}
for rel, digest in reviewed.items():
    current = P.CODE / rel
    reviewed_current[rel] = sha(current)
    if reviewed_current[rel] != digest:
        assert rel == 'hierarchy/reviewed/student-corrections.json', rel
        before = read(NATIVE / rel)
        after = read(current)
        assert [r for r in before if r.get('school') == 'sjtu'] == [r for r in after if r.get('school') == 'sjtu']
code_commit = native['report.json']['provenance']['code']['commit']
subprocess.run(['git', '-C', str(P.CODE), 'merge-base', '--is-ancestor', code_commit, 'HEAD'], check=True)
subprocess.run(['git', '-C', str(P.CODE), 'diff', '--exit-code', code_commit, 'HEAD', '--', 'tools/pihier', 'tools/pi_hierarchy.py', 'tools/datebounds.py', 'tools/dblp_dump_persons.py', 'schools/sjtu.toml'], check=True)
bindings = read(P.data('identity-bindings-school.json', 'sjtu'))
identifier_deltas = []
period_proofs = []
for name in sorted(selected):
    before, after = oldby[name], newby[name]
    for field in ['personIds', 'departments', 'piBasis', 'lab', 'title', 'rank', 'notOpenAlex', 'mixedOpenAlex', 'blockedClusters', 'orcid', 'orcidIds', 'reviewedOpenAlex', 'listings']:
        assert before.get(field) == after.get(field), (name, field)
    if before['dblp'] != after['dblp']:
        assert after['dblp'] == bindings[name]['dblp']
        identifier_deltas.append(dict(pi=name, before=before['dblp'], after=after['dblp'], basis='previously_committed_exact_source_binding'))
    if before['periods'] != after['periods']:
        assert name == '王钰'
        for period in after['periods']:
            period_proofs.extend(check_quote(e) for e in period['evidence'])
# The144th lab is an existing per-work approval, independent of DBLP restoration.
assert bindings['王涛']['source_owned_publication_review']['decision'] == 'owned_per_work_only'
wang_tao_proofs = [check_quote(e) for e in bindings['王涛']['source_owned_publication_review']['evidence']]
for proof in period_proofs + wang_tao_proofs:
    source_checks[proof['path']] = proof['sha256']
added = [r for r in native['lab_papers.jsonl.gz'] if r['pi'] in selected]
assert len(added) == 5380 and all(2016 <= r['year'] <= 2026 for r in added)
assert all(r.get('identity') and r.get('appointment') and r.get('authorship') for r in added)
assert {r['pi'] for r in added} == selected
rows = old['lab_papers.jsonl.gz'] + added
assert len({(r['pi'], r['oa']) for r in rows}) == len(rows)
students = old['students.json']
valid = {name: {s['person'] for s in ss} for name, ss in students.items()}
added_links = [r for r in native['student_papers.jsonl.gz'] if r['pi'] in selected and r['student'] in valid.get(r['pi'], set())]
links = old['student_papers.jsonl.gz'] + added_links
assert len({(r['pi'], r['student'], r['oa']) for r in links}) == len(links)
pc = collections.Counter(r['pi'] for r in rows)
lc = collections.Counter(r['pi'] for r in links)
pis = []
for original in old['pis.json']:
    name = original['pi']
    pi = copy.deepcopy(newby[name] if name in selected else original)
    if name in selected:
        # Retain canonical name renderings and all durable IDs.
        pi['names'] = original['names']
        for field in ['atlasId', 'labId', 'appointments', 'asStudent']:
            if field in original:
                pi[field] = original[field]
        pi['counts'] = dict(pi['counts'], labPapers=pc[name], students=original['counts']['students'], members=original['counts'].get('members', len(students.get(name, []))), studentPaperLinks=lc[name])
    pis.append(pi)
report = copy.deepcopy(old['report.json'])
counts = report['counts']
counts.update(pis=len(pis), lab_papers=len(rows), student_paper_links=len(links), pis_with_lab_papers=sum(bool(pc[p['pi']]) for p in pis), pis_with_reviewed_identity_hold=sum(bool(p.get('identityHold')) for p in pis), labs_with_student_papers=len({r['pi'] for r in links}), pis_complete_chain=sum(bool(p['counts']['students'] and pc[p['pi']] and lc[p['pi']]) for p in pis))
for prefix, items, field in [('identity:', rows, 'identity'), ('student_link:', links, 'basis')]:
    for key in list(counts):
        if key.startswith(prefix):
            del counts[key]
    counts.update({prefix + str(key): value for key, value in collections.Counter(r.get(field) for r in items).items()})
report['pisWithoutPapers'] = sorted(p['pi'] for p in pis if not pc[p['pi']])
assert len(report['pisWithoutPapers']) == 73
stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
report['builtAt'] = stamp
proof = dict(at_utc=stamp, school='sjtu', status='prepared', labs_recovered=144, added_paper_links=len(added), added_student_paper_links=len(added_links), before_zero=217, after_zero=73, papers_before=len(old['lab_papers.jsonl.gz']), papers_after=len(rows), total_pi_labs=len(pis), native_code_commit=code_commit, canonical_preimages=pre, native_source_hashes={name: sha(O.out_part(NATIVE, 'sjtu', 'derived', layout='school') / name) for name in native}, reviewed_inputs_current=reviewed_current, identifier_deltas=identifier_deltas, wang_yu_period_proofs=period_proofs, wang_tao_per_work_proofs=wang_tao_proofs, source_artifacts=source_checks, students_preserved=True, original_paper_rows_preserved=True, original_student_paper_rows_preserved=True, non_target_pi_records_preserved=True, no_new_reviewed_identity_decisions=True, scope='All qualifying native paper links for144 previously empty SJTU labs. Existing rows and memberships remain unchanged.143 recoveries use independently reviewed restoration of already approved DBLP cache records; Wang Tao uses a previously committed exact owned-work approval. This is an additive recovery, not a whole-school completeness certification. Legacy diagnostic counters not recounted retain their former values.')
save(B / 'additive-native-provenance.json', proof)
report['provenance']['inputs'][str(B / 'additive-native-provenance.json')] = dict(sha256=sha(B / 'additive-native-provenance.json'), bytes=(B / 'additive-native-provenance.json').stat().st_size, modified=stamp)
for name, value in [('pis.json', pis), ('students.json', students), ('lab_papers.jsonl.gz', rows), ('student_papers.jsonl.gz', links), ('report.json', report)]:
    save(OUT / name, value)
# Count actual catalog copies for the new paper keys, then preserve old decisions.
save(B / 'new-paper-links.jsonl.gz', added)
get, put = P.data, P.data_w
P.data = lambda name, school=None, *a, **kw: B / 'new-paper-links.jsonl.gz' if name == 'lab_papers.jsonl.gz' else B / 'absent-ledger.jsonl.gz' if name == 'unavailable.jsonl.gz' else get(name, school, *a, **kw)
P.data_w = lambda name, school=None, *a, **kw: B / 'new-copies.json' if name == 'copies.json' else put(name, school, *a, **kw)
try:
    C.run('sjtu')
finally:
    P.data, P.data_w = get, put
new_copies = read(B / 'new-copies.json')
copy_papers = dict(new_copies['papers'])
copy_papers.update(old['copies.json']['papers'])
assert all(copy_papers[key] == value for key, value in old['copies.json']['papers'].items())
assert {r['work'] or r['oa'] for r in added} <= copy_papers.keys()
summary = {key: value for key, value in old['copies.json']['summary'].items() if key in ['school', 'counted_at', 'ledger_built_at']}
copy_counts = collections.Counter()
for record in copy_papers.values():
    status = record['status']
    copy_counts['local' if status in C.LOCAL else status] += 1
    if status == 'needs_access_review':
        copy_counts['access_cause:' + str(record.get('access_cause'))] += 1
    if status not in C.LOCAL and record.get('unavailable_reason'):
        copy_counts['unavailable:' + record['unavailable_reason']] += 1
summary.update(copy_counts, lab_papers=len(copy_papers), local_share=round(copy_counts['local'] / max(1, len(copy_papers)), 3))
save(OUT / 'copies.json', dict(summary=summary, papers=copy_papers))
for stem, name in zip(STEMS, NAMES):
    errors = schema_check.validate_file(OUT / name, read(P.CODE / 'schemas' / (stem + '.schema.json')))
    assert not errors, (name, errors[:5])
for pi in pis:
    assert pi['counts']['labPapers'] == pc[pi['pi']]
    assert pi['counts']['studentPaperLinks'] == lc[pi['pi']]
    if pi['pi'] not in selected:
        assert pi == oldby[pi['pi']]
for name in ['students.json']:
    assert read(OUT / name) == old[name]
raw_restore = {}
cache_audit = read(SOURCE / 'sjtu-dblp-cache-investigation.json')
for name in ['dblp-dump-persons-school.json.gz', 'dblp-dump-pages-school.json.gz']:
    target = P.data(name, 'sjtu')
    source = SOURCE / 'sjtu-dblp-private' / name
    assert sha(target) == cache_audit['canonical_input_sha256_unchanged'][str(target)]
    raw_restore[str(target)] = dict(source=str(source), preimage_sha256=sha(target), prepared_sha256=sha(source))
proof.update(schemas_passed=6, copies_preserved=len(old['copies.json']['papers']), new_copy_records=len(copy_papers) - len(old['copies.json']['papers']), raw_restore=raw_restore)
save(B / 'promotion-validation.json', proof)
targets = {pre[name]['path']: dict(source=str(OUT / name), preimage_sha256=pre[name]['sha256'], prepared_sha256=sha(OUT / name)) for name in NAMES}
targets.update(raw_restore)
save(B / 'prepared-apply.json', dict(targets=targets, source_artifacts=source_checks, reviewed_inputs_current=reviewed_current, native_code_commit=code_commit))
lab_rows = [dict(school='sjtu', pi=name, before=0, after=pc[name], departments='; '.join(oldby[name]['departments']), lab_url=oldby[name]['lab'].get('url', ''), identity_basis='restored_preapproved_dblp' if name in reviewby else 'existing_owned_per_work_approval') for name in sorted(selected)]
for filename, data in [('lab-summary.csv', lab_rows), ('papers-added.csv', [dict(school='sjtu', pi=r['pi'], year=r['year'], title=r['title'], doi=r.get('doi'), oa=r['oa'], identity=r['identity'], appointment_json=json.dumps(r['appointment'], ensure_ascii=False)) for r in added])]:
    with (REPORT / filename).open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
save(REPORT / 'promotion-validation.json', proof)
save(REPORT / 'final-selection.json', lab_rows)
print(json.dumps({k: proof[k] for k in ['labs_recovered', 'added_paper_links', 'added_student_paper_links', 'before_zero', 'after_zero', 'papers_before', 'papers_after', 'schemas_passed']}, indent=2), flush=True)
