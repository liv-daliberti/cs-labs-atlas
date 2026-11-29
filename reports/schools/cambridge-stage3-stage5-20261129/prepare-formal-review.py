"""Verify the completed candidate and reconcile only website PI keys for review."""
import argparse
import datetime
import hashlib
import json
import shutil
from pathlib import Path

import atlas_paths as P
import stage_gate as G

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--candidate', type=int, required=True)
args = parser.parse_args()
tag = f'candidate-{args.candidate:02d}'
base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
freeze = json.loads((base / (tag + '-input-freeze.json')).read_text())
for item in freeze['reviewed']:
    assert sha(Path(item['path'])) == item['sha256'], item['name']
pis_path = P.data('pis.json', 'cambridge')
pis = json.loads(pis_path.read_text())
native = {p['pi']: p for p in pis}
assert len(pis) == len(native) == 182
baseline = json.loads((base / 'baseline/canonical-native/pis.json').read_text())
for old in baseline:
    current = native[old['pi']]
    assert set(old.get('dblp') or []) <= set(current.get('dblp') or []), old['pi']
    assert set(old.get('orcid') or []) <= set(current.get('orcid') or []), old['pi']
assert [p['pi'] for p in pis if not (p['counts'].get('verifiedWorks') or p['counts'].get('labPapers'))] == ['Mike Gordon']
census_names = sorted(p['name'] for p in G.pis_of('cambridge'))
assert sorted(native) == census_names
homes = json.loads(P.data('home-departments-school.json', 'cambridge').read_text())
assert len(homes) == 182
assert all(h['status'] == 'accepted' and h['home_department'] in G.known_homes('cambridge') for h in homes)
checks = json.loads((base / 'chronology-existing-reader-source-precheck.json').read_text())
yields = []
for case in checks['cases']:
    row = native[case['name']]
    years = sorted({s['year'] for s in row['listings']})
    assert years == case['admitted_years'], (case['name'], years)
    counts = row['counts']
    assert counts.get('verifiedWorks', 0) or counts.get('labPapers', 0), (case['name'], counts)
    yields.append(dict(name=case['name'], listing_years=years, counts=counts))
assert 2026 not in {s['year'] for s in native['Ivan Vulić']['listings']}
web_path = P.data('lab-websites.json', 'cambridge')
web = json.loads(web_path.read_text())
assert sorted(r['pi'] for r in web['labs']) == census_names
rows_sha = hashlib.sha256(json.dumps(web['labs'], sort_keys=True).encode()).hexdigest()
before = base / (tag + '-website-before-native-key-reconciliation.json')
assert not before.exists()
shutil.copyfile(web_path, before)
web['pi_keys'] = census_names
web['native_key_reconciliation'] = dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    native_sha256=sha(pis_path), source_reviewed_rows_sha256=rows_sha,
    method='Key-only reconciliation; all182 source-reviewed scientific website records unchanged.')
web_path.write_text(json.dumps(web, indent=1, ensure_ascii=False) + '\n')
branch = P.reviewed_path('lab-websites.json', 'cambridge', code=Path.cwd())
shutil.copyfile(web_path, branch)
assert hashlib.sha256(json.dumps(json.loads(branch.read_text())['labs'], sort_keys=True).encode()).hexdigest() == rows_sha
names = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
         'report.json', 'home-departments-school.json', 'census-faculty.json', 'listings.json')
receipt = dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(), producer_commit=freeze['code_commit'],
    native_pis=182, accepted_homes=182, new_identity_yields=yields, website_key_count=len(census_names),
    website_rows_unchanged_sha256=rows_sha, native={n: dict(path=str(P.data(n, 'cambridge')), sha256=sha(P.data(n, 'cambridge'))) for n in names})
output = base / (tag + '-native-readiness.json')
assert not output.exists()
output.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
print(json.dumps(dict(pis=len(native), homes=len(homes), identities=yields), indent=2, ensure_ascii=False))
