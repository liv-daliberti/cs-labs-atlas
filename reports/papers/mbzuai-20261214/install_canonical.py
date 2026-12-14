"""Back up canonical inputs, then adopt the independently reviewed private recovery."""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
from pathlib import Path
import atlas_paths as P

out = Path(os.environ['MBZUAI_REPORT'])
private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
assert P.overlay_main() is None and P.CODE.resolve() != private
baseline = json.loads((out / 'baseline.json').read_text())
for name, record in baseline.items():
    assert hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest() == record['sha256'], (name, 'canonical baseline changed; review before adopting')
backup = out.parent / 'canonical-before-activation'
assert not backup.exists(), 'Never overwrite the pre-activation backup.'
backup.mkdir()
manifest = {}
seen = set()
for name, _, flat, split in P.DATA_FILES:
    if '{school}' not in flat and '{school}' not in split:
        continue
    path = P.data(name, 'mbzuai')
    if not path.is_file() or path.resolve() in seen:
        continue
    seen.add(path.resolve())
    target = backup / name
    if path.suffix == '.sqlite':
        with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(target) as dst:
            src.backup(dst)
    else:
        shutil.copy2(path, target)
    manifest[name] = dict(path=str(path), sha256=hashlib.sha256(target.read_bytes()).hexdigest())
(backup / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')

names = ['pi-works.sqlite', 'labpage-captures.sqlite', 'labpage-audit-captures.sqlite', 'dblp-dump-persons-school.json.gz',
         'dblp-dump-pages-school.json.gz', 'dblp-ids.json']
env = dict(os.environ, CS_ATLAS_CODE=str(private), CS_ATLAS_HIERARCHY=str(private / 'hierarchy'),
           CS_ATLAS_SCHOOLS_TREE=str(private / 'school-data'), CS_ATLAS_LISTINGS=str(private / 'listings'))
code = 'import json, atlas_paths as P; print(json.dumps({n: str(P.data(n,"mbzuai")) for n in ' + repr(names) + '}))'
sources = json.loads(subprocess.check_output([str(P.PY), '-c', code], env=env, text=True))
adopted = {}
for name in names:
    source = Path(sources[name])
    if name == 'labpage-captures.sqlite' and not source.exists():
        assert not P.data(name, 'mbzuai').exists(), 'An existing optional store must be conserved.'
        continue
    assert source.resolve().is_relative_to(private), source
    destination = P.data_w(name, 'mbzuai')
    if name.endswith('.sqlite'):
        with sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
            if name in {'labpage-captures.sqlite', 'labpage-audit-captures.sqlite'} and destination.stat().st_size:
                prior = set(dst.execute('select url,sha256 from captures'))
                assert prior <= set(src.execute('select url,sha256 from captures')), 'Original captures must be preserved.'
            src.backup(dst)
    else:
        shutil.copy2(source, destination)
    adopted[name] = dict(path=str(destination), sha256=hashlib.sha256(destination.read_bytes()).hexdigest())
(out / 'canonical-adopted-inputs.json').write_text(json.dumps(adopted, indent=2) + '\n')
print(json.dumps(dict(backed_up=len(manifest), adopted=list(adopted))), flush=True)
