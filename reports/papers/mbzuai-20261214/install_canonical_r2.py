"""Install retained metadata after exact repaired reviewed inputs have landed.

Native scientific packages are never copied here. The following native rebuild
must match the independently frozen private outputs and repeat conservation.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
from pathlib import Path

import atlas_paths as P

assert P.overlay_main() is None
out = Path(os.environ['MBZUAI_REPORT'])
repair = out / 'repair-r2'
private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
expected_path = repair / 'final-private-verification.json'
expected = json.loads(expected_path.read_text())
expected_sha = hashlib.sha256(expected_path.read_bytes()).hexdigest()
assert expected['source_class_summary']['complete_publisher_class'] and not expected['paper_accuracy_accepted']
assert not expected['unrepaired_prior_failed_cases'] and not expected['unexplained_removed_claims']
for name, sha in expected['reviewed_hashes'].items():
    assert hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest() == sha, (name, 'reviewed input is not the landed verified candidate')
receipt_path = repair / 'canonical-input-installation.json'
if receipt_path.exists():
    receipt = json.loads(receipt_path.read_text())
    assert receipt['private_verification_sha256'] == expected_sha
    for name, record in receipt['adopted'].items():
        assert hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest() == record['sha256'], (name, 'installed metadata changed; investigate before retrying')
    print('Exact repaired metadata already installed; native rebuild may resume.', flush=True)
    raise SystemExit(0)
baseline = json.loads((out / 'baseline.json').read_text())
for name, record in baseline.items():
    assert hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest() == record['sha256'], (name, 'original canonical science changed')

backup = repair / 'canonical-before-activation'
assert not backup.exists(), 'Never overwrite a canonical pre-activation backup.'
backup.mkdir()
saved, seen = {}, set()
for name, _, flat, split in P.DATA_FILES:
    if '{school}' not in flat and '{school}' not in split:
        continue
    source = P.data(name, 'mbzuai')
    if not source.is_file() or source.resolve() in seen:
        continue
    seen.add(source.resolve())
    target = backup / name
    if source.suffix == '.sqlite':
        with sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(target) as dst:
            src.backup(dst)
    else:
        shutil.copy2(source, target)
    saved[name] = dict(path=str(source), sha256=hashlib.sha256(target.read_bytes()).hexdigest())
(backup / 'MANIFEST.json').write_text(json.dumps(saved, indent=2) + '\n')

names = ['pi-works.sqlite', 'labpage-captures.sqlite', 'labpage-audit-captures.sqlite',
         'dblp-dump-persons-school.json.gz', 'dblp-dump-pages-school.json.gz', 'dblp-ids.json']
env = dict(os.environ, CS_ATLAS_CODE=str(private), CS_ATLAS_HIERARCHY=str(private / 'hierarchy'),
           CS_ATLAS_SCHOOLS_TREE=str(private / 'school-data'), CS_ATLAS_LISTINGS=str(private / 'listings'))
script = 'import atlas_paths as P,json; print(json.dumps(dict(files={n:str(P.data(n,"mbzuai")) for n in ' + repr(names) + '}, store=str(P.store("mbzuai")))))'
sources = json.loads(subprocess.check_output([str(P.PY), '-c', script], env=env, text=True))
adopted = {}
for name in names:
    source = Path(sources['files'][name])
    target = P.data_w(name, 'mbzuai')
    if not source.exists():
        assert name == 'labpage-captures.sqlite' and not target.exists()
        continue
    assert source.resolve().is_relative_to(private)
    if source.suffix == '.sqlite':
        with sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(target) as dst:
            if 'captures.sqlite' in name and target.stat().st_size:
                prior = set(dst.execute('select url,sha256 from captures'))
                assert prior <= set(src.execute('select url,sha256 from captures')), 'Conserve every original capture key.'
            src.backup(dst)
    else:
        shutil.copy2(source, target)
    adopted[name] = dict(path=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest())

date_sources = Path(sources['store']) / 'metadata/publication-date-sources'
target_sources = P.store('mbzuai') / 'metadata/publication-date-sources'
target_sources.mkdir(parents=True, exist_ok=True)
retained = {}
reviews = json.loads(P.data('publication-date-review.json', 'mbzuai').read_text())['decisions']
for review in reviews:
    filename = review['source']['source_file']
    source = date_sources / filename
    raw = source.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == review['source']['sha256']
    target = target_sources / filename
    if target.exists():
        assert target.read_bytes() == raw, 'Never replace a retained original.'
    else:
        target.write_bytes(raw)
    retained[filename] = review['source']['sha256']
receipt_path.write_text(json.dumps(dict(private_verification_sha256=expected_sha, backup=str(backup), adopted=adopted,
    publisher_date_originals=retained, scientific_packages_copied=False), indent=2) + '\n')
print(json.dumps(dict(installed_metadata=list(adopted), retained_date_originals=len(retained), scientific_packages_copied=False)), flush=True)
