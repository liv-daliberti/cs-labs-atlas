"""Verify NYU source repairs privately, preserving every admitted business fact."""
import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys

import atlas_paths as P
import overlay_root as O
import school_closeout as C

KEY = 'nyu'
ROOT = P.SCRATCH / 'stage5-nyu-20261206'
OVERLAY = ROOT / 'overlay'
OUT = ROOT / os.environ.get('ATLAS_NYU_NATIVE_RUN', 'native')
OUT.mkdir(exist_ok=True)
assert not (OUT / 'input-seal.json').exists(), 'Use a fresh output directory for a new run'
SPECS = C.input_specs(KEY)


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in SPECS.items()}


def rows(path, name):
    if name.endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as stream:
            return [json.loads(line) for line in stream]
    return json.loads(path.read_text())


def facts(root=None):
    def read(name):
        path = P.data(name, KEY) if root is None else O.out_part(root, KEY, 'derived', layout=O.layout_of()) / name
        return rows(path, name)
    students = read('students.json')
    def encoded(row):
        return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return {
        'pis': {r['pi'] for r in read('pis.json')},
        'student_rows': {encoded(dict(pi=pi, **s)) for pi, members in students.items() for s in members},
        'lab_paper_claims': {encoded({k: r.get(k) for k in ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date')}) for r in read('lab_papers.jsonl.gz')},
        'student_paper_claims': {encoded(r) for r in read('student_papers.jsonl.gz')},
    }


before = state()
admitted = facts()
source_root = Path(os.environ['CS_ATLAS_TOOLS']).parent
patches = {}
for name in ('identity-bindings-school.json', 'census-overrides-school.json', 'audit-identity.json', 'pi-publication-lists.json'):
    source = P.data(name, KEY, root=source_root, layout='split')
    if not source.exists():
        continue
    target = O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / name
    assert target.read_bytes() == source.read_bytes(), ('Private reviewed source differs from committed source', name)
    patches[name] = {'sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'source': str(source)}
private_env = dict(os.environ, CS_ATLAS_CODE=str(OVERLAY), CS_ATLAS_WORK=str(OVERLAY),
                   CS_ATLAS_HIERARCHY=str(OVERLAY / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(OVERLAY / 'school-data'),
                   CS_ATLAS_CENSUS=str(OVERLAY / 'census'), CS_ATLAS_LISTINGS=str(OVERLAY / 'listings'),
                   CS_ATLAS_PERIODS=str(OVERLAY / 'periods'), CS_ATLAS_CAPTURES=str(OVERLAY / 'captures'))
preflight = "from pathlib import Path;import atlas_paths as P,sys;r=Path(sys.argv[1]).resolve();assert all(r in P.data(n,'nyu').resolve().parents for n in ['pis.json','students.json','lab_papers.jsonl.gz','report.json','identity-bindings-school.json']);print('PRIVATE_NYU_PATHS_VERIFIED',flush=True)"
subprocess.run([sys.executable, '-c', preflight, str(OVERLAY)], env=private_env, check=True)
seal = {'school': KEY, 'code_commit': os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], 'canonical_inputs': before,
        'patches': patches, 'started_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'admitted_fact_counts': {k: len(v) for k, v in admitted.items()}}
(OUT / 'input-seal.json').write_text(json.dumps(seal, indent=2) + '\n')
subprocess.run([sys.executable, '-u', str(Path(os.environ['CS_ATLAS_TOOLS']) / 'pi_hierarchy.py'), KEY], env=private_env, check=True)
check = """import json,sys;from pathlib import Path;import stage_gate as G;out=Path(sys.argv[1]);g={str(i):G.evaluate('nyu',str(i)) for i in range(6)};(out/'gates.json').write_text(json.dumps({'school':'nyu','gates':g,'all_0_to_5_pass':all(v['gate']=='pass' for v in g.values())},indent=2)+'\\n');print('PRIVATE_NYU_GATES',{k:len(v['items']) for k,v in g.items()},flush=True)"""
subprocess.run([sys.executable, '-c', check, str(OUT)], env=private_env, check=True)
candidate = facts(OVERLAY)
comparison = {k: {'before': len(admitted[k]), 'after': len(candidate[k]), 'missing': sorted(admitted[k] - candidate[k]),
                  'added': sorted(candidate[k] - admitted[k])} for k in admitted}
after = state()
changed = [p for p in before if before[p] != after[p]]
receipt = {'school': KEY, 'code_commit': os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], 'canonical_unchanged': not changed,
           'changed_canonical_inputs': changed, 'preservation': comparison,
           'all_admitted_facts_preserved': not any(v['missing'] for v in comparison.values()),
           'finished_at_utc': dt.datetime.now(dt.timezone.utc).isoformat()}
(OUT / 'preservation.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
assert not changed, ('Canonical inputs changed', changed)
assert receipt['all_admitted_facts_preserved'], 'Review exact lost facts before considering this candidate'
print('PRIVATE_NYU_NATIVE_FINISHED', {k: (v['before'], v['after']) for k, v in comparison.items()}, flush=True)

package = OUT / 'package'
package.mkdir()
manifest = {}
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
    source = O.out_part(OVERLAY, KEY, 'derived', layout=O.layout_of()) / name
    target = package / name
    shutil.copy2(source, target)
    manifest[name] = {'sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'bytes': target.stat().st_size}
(OUT / 'package-sha256.json').write_text(json.dumps(manifest, indent=2) + '\n')
