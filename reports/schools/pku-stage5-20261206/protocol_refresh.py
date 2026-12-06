"""Refresh PKU stock identity targets privately; retain all admitted inputs."""
import copy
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
OUT = ROOT / 'protocol-refresh'
OVERLAY = OUT / 'overlay'
SOURCE = Path(os.environ['CS_ATLAS_TOOLS']).parent
OUT.mkdir(parents=True, exist_ok=True)
assert not (OUT / 'input-seal.json').exists(), 'Use a fresh run directory'
SPECS = C.input_specs(KEY)


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in SPECS.items()}


before = state()
O.build(KEY, OVERLAY, worktree=Path(os.environ['SNAPSHOT_REPO']), private=True)
for folder in {O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()), P.data('census-overrides.json', root=OVERLAY).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
# Overlay discovery requires a real git worktree. Replace every tracked
# reviewed file with the exact bytes from this job's immutable archive.
for part, target in [(P.data('identity-bindings-school.json', KEY, root=SOURCE, layout='split').parent, O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of())),
                     (P.data('census-overrides.json', root=SOURCE, layout='split').parent, P.data('census-overrides.json', root=OVERLAY).parent)]:
    for source in part.rglob('*'):
        if source.is_file():
            destination = target / source.relative_to(part)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

env = dict(os.environ, CS_ATLAS_CODE=str(OVERLAY), CS_ATLAS_WORK=str(OVERLAY),
           CS_ATLAS_HIERARCHY=str(OVERLAY / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(OVERLAY / 'school-data'),
           CS_ATLAS_CENSUS=str(OVERLAY / 'census'), CS_ATLAS_LISTINGS=str(OVERLAY / 'listings'),
           CS_ATLAS_PERIODS=str(OVERLAY / 'periods'), CS_ATLAS_CAPTURES=str(OVERLAY / 'captures'))


def call(tool, *args):
    subprocess.run([sys.executable, '-u', str(Path(os.environ['CS_ATLAS_TOOLS']) / tool), KEY, *args], env=env, check=True)


def inline(code):
    subprocess.run([sys.executable, '-c', code, str(OUT)], env=env, check=True)


inline("from pathlib import Path;import atlas_paths as P,sys;r=Path(sys.argv[1]).resolve();assert all(r in P.data(n,'pku').resolve().parents for n in ['pis.json','students.json','lab_papers.jsonl.gz','census-faculty.json','identity-bindings-school.json']);print('PRIVATE_PKU_PATHS_VERIFIED',flush=True)")
# The prepared cache is an additional source, never a replacement. Preserve
# every prior metadata item, publication record and normalized-name mapping.
oldpath = P.data('dblp-dump-persons-school.json.gz', KEY)
prepared = P.SCRATCH / 'first40-stage05-20261203' / 'pku' / 'refreshed-dblp-persons-school.json.gz'
old = json.loads(gzip.decompress(oldpath.read_bytes()))
fresh = json.loads(gzip.decompress(prepared.read_bytes()))


def union(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        result = copy.deepcopy(a)
        for k, value in b.items():
            result[k] = union(result[k], value) if k in result else copy.deepcopy(value)
        return result
    if isinstance(a, list) and isinstance(b, list):
        result = copy.deepcopy(a)
        for value in b:
            if value not in result:
                result.append(copy.deepcopy(value))
        return result
    assert a == b, ('Conflicting source scalar; review before combining', a, b)
    return a


merged = union(old, fresh)
bib = O.out_part(OVERLAY, KEY, 'raw', layout=O.layout_of()) / oldpath.name
assert not bib.is_symlink()
bib.write_bytes(gzip.compress(json.dumps(merged, ensure_ascii=False).encode(), mtime=0))
dump(OUT / 'bibliography-union.json', dict(canonical_path=str(oldpath), canonical_sha256=hashlib.sha256(oldpath.read_bytes()).hexdigest(),
     prepared_path=str(prepared), prepared_sha256=hashlib.sha256(prepared.read_bytes()).hexdigest(),
     canonical_persons=len(old['persons']), prepared_persons=len(fresh['persons']), merged_persons=len(merged['persons']),
     canonical_by_name=len(old['by_name']), merged_by_name=len(merged['by_name']),
     every_original_person_and_record_preserved=all(union(v, merged['persons'][pid]) == merged['persons'][pid] for pid, v in old['persons'].items()),
     every_original_name_mapping_preserved=all(set(v) <= set(merged['by_name'][n]) for n, v in old['by_name'].items())))
assert state() == before, 'Canonical changed during preparation'
dump(OUT / 'input-seal.json', dict(school=KEY, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before, overlay=str(OVERLAY)))
call('census_build.py')
# Stock DBLP selection reads census aliases rather than the native override
# layer. Supply only the already-reviewed literal aliases as private query
# targets; this is neither pinyin generation nor an identifier decision.
inline("""import atlas_paths as P,census_overrides as CO,json,sys
from pathlib import Path
out=Path(sys.argv[1]);p=P.data('census-faculty.json','pku');c=json.loads(p.read_text());ov=CO.section('pku');receipt=[]
for row in c['faculty']:
 o=ov.get(row['name']) or {};aliases=o.get('aliases') or []
 if aliases:
  receipt.append(dict(name=row['name'],prior_aliases=row.get('aliases') or [],reviewed_aliases=aliases,evidence=o.get('alias_evidence') or [],why=o.get('why_aliases')))
  row['aliases']=list(dict.fromkeys(list(row.get('aliases') or [])+aliases))
p.write_text(json.dumps(c,ensure_ascii=False,indent=1)+'\\n')
(out/'existing-reviewed-alias-targets.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\\n')
(out/'pre-stock-dblp-ids.json').write_bytes(P.data('dblp-ids.json','pku').read_bytes())
print('EXISTING_REVIEWED_ALIAS_TARGETS',len(receipt),flush=True)
""")
call('dblp_ids_school.py')
inline("""import atlas_paths as P,json,sys
from pathlib import Path
out=Path(sys.argv[1]);p=P.data('dblp-ids.json','pku');new=json.loads(p.read_text());old=json.loads((out/'pre-stock-dblp-ids.json').read_text());(out/'fresh-stock-dblp-ids.json').write_bytes(p.read_bytes());kept=[];conflicts=[]
for n,v in old.items():
 if not v.get('pid'):continue
 if (new.get(n) or {}).get('pid') and new[n]['pid']!=v['pid']:conflicts.append(dict(name=n,prior=v,fresh=new[n]))
 if not (new.get(n) or {}).get('pid'):new[n]=v;kept.append(n)
assert not conflicts,conflicts
p.write_text(json.dumps(new,ensure_ascii=False,indent=1)+'\\n');(out/'stock-id-merge.json').write_text(json.dumps(dict(preserved_existing_bindings=kept,conflicts=conflicts),ensure_ascii=False,indent=2)+'\\n');print('PRIOR_BINDINGS_RETAINED',len(kept),flush=True)
""")
call('census_build.py')
call('oa_identity_school.py', '--dry-run')
call('home_departments_school.py')
inline("""import stage_gate as G,json,sys
from pathlib import Path
g={str(i):G.evaluate('pku',str(i)) for i in range(6)};(Path(sys.argv[1])/'pre-native-gates.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');print('PRE_NATIVE_GATES',[(i,v['gate'],len(v['items'])) for i,v in g.items()],flush=True)
""")
after = state()
changed = [p for p in before if before[p] != after[p]]
dump(OUT / 'canonical-guard.json', dict(canonical_unchanged=not changed, changed=changed))
assert not changed, changed
print('PKU_PROTOCOL_REFRESH_FINISHED', flush=True)
