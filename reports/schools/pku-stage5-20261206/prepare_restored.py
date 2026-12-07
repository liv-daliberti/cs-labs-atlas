"""Replay stock identity inputs with exact restored admitted PKU evidence."""
import json
import copy
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O

KEY = 'pku'
ROOT = P.SCRATCH / 'stage5-pku-20261206'
OVERLAY = ROOT / os.environ.get('ATLAS_PKU_PREP_OVERLAY', 'restored-admission-overlay')
SOURCE = Path(os.environ['CS_ATLAS_TOOLS']).parent
assert not OVERLAY.exists(), 'Fresh immutable rerun only'
O.build(KEY, OVERLAY, worktree=Path(os.environ['SNAPSHOT_REPO']), private=True)
for folder in {O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()), P.data('census-overrides.json', root=OVERLAY).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
for source_dir, target_dir in [(P.data('identity-bindings-school.json', KEY, root=SOURCE, layout='split').parent, O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of())),
                               (P.data('census-overrides.json', root=SOURCE, layout='split').parent, P.data('census-overrides.json', root=OVERLAY).parent)]:
    for source in source_dir.rglob('*'):
        if source.is_file():
            target = target_dir / source.relative_to(source_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
base = ROOT / 'protocol-refresh' / 'overlay'
for part, name in [('raw', 'dblp-dump-persons-school.json.gz'), ('derived', 'dblp-ids.json')]:
    source = O.out_part(base, KEY, part, layout=O.layout_of()) / name
    target = O.out_part(OVERLAY, KEY, part, layout=O.layout_of()) / name
    assert not target.is_symlink()
    shutil.copy2(source, target)
if os.environ.get('ATLAS_PKU_EXTRA_BIB'):
    extra = ROOT / os.environ['ATLAS_PKU_EXTRA_BIB']
    target = O.out_part(OVERLAY, KEY, 'raw', layout=O.layout_of()) / 'dblp-dump-persons-school.json.gz'

    def lossless_union(a, b):
        if isinstance(a, dict) and isinstance(b, dict):
            result = copy.deepcopy(a)
            for k, value in b.items():
                result[k] = lossless_union(result[k], value) if k in result else copy.deepcopy(value)
            return result
        if isinstance(a, list) and isinstance(b, list):
            return a + [value for value in b if value not in a]
        assert a == b, ('Conflicting source scalar', a, b)
        return a

    old = json.loads(gzip.decompress(target.read_bytes()))
    combined = lossless_union(old, json.loads(gzip.decompress(extra.read_bytes())))
    target.write_bytes(gzip.compress(json.dumps(combined, ensure_ascii=False).encode(), mtime=0))
    assert all(lossless_union(person, combined['persons'][pid]) == combined['persons'][pid] for pid, person in old['persons'].items())
    assert all(set(pids) <= set(combined['by_name'][name]) for name, pids in old['by_name'].items())
    print('ADDITIONAL_BIBLIOGRAPHY_LOSSLESS', len(old['persons']), len(combined['persons']), flush=True)
for name in ('group-source-evidence.json', 'identity-bindings-school.json'):
    source = P.data(name, KEY, root=SOURCE, layout='split')
    target = O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / name
    assert source.read_bytes() == target.read_bytes(), name
recovery_review = P.school_part(KEY, 'reviewed', root=SOURCE, layout='split') / 'paper-recovery-review.json'
if recovery_review.exists():
    import paper_recoveries
    target = O.out_part(OVERLAY, KEY, 'work', layout=O.layout_of()) / 'dblp-recovered.jsonl.gz'
    assert target.parent.resolve().is_relative_to(OVERLAY.resolve())
    old_recoveries = [json.loads(line) for line in gzip.open(target, 'rt')] if target.exists() else []
    result = paper_recoveries.materialize(recovery_review, SOURCE, target)
    new_recoveries = {(row['pi'], row['dblp_key']): row for row in map(json.loads, gzip.open(target, 'rt'))}
    assert all(new_recoveries[(row['pi'], row['dblp_key'])] == row for row in old_recoveries), 'Existing recovery source changed'
    print('EXACT_SOURCE_RECOVERY_MATERIALIZED_LOSSLESS', result, flush=True)
env = dict(os.environ, CS_ATLAS_CODE=str(OVERLAY), CS_ATLAS_WORK=str(OVERLAY),
           CS_ATLAS_HIERARCHY=str(OVERLAY / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(OVERLAY / 'school-data'),
           CS_ATLAS_CENSUS=str(OVERLAY / 'census'), CS_ATLAS_LISTINGS=str(OVERLAY / 'listings'),
           CS_ATLAS_PERIODS=str(OVERLAY / 'periods'), CS_ATLAS_CAPTURES=str(OVERLAY / 'captures'))
for name in ('census_build.py', 'home_departments_school.py'):
    subprocess.run([sys.executable, '-u', str(Path(os.environ['CS_ATLAS_TOOLS']) / name), KEY], env=env, check=True)
groups = json.loads((O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / 'group-source-evidence.json').read_text())
assert len(groups) == 100
os.environ['ATLAS_PKU_OVERLAY'] = str(OVERLAY.relative_to(ROOT))
os.environ.setdefault('ATLAS_PKU_NATIVE_RUN', 'native-restored-admission')
subprocess.run([sys.executable, '-u', str(SOURCE / 'reports' / 'schools' / 'pku-stage5-20261206' / 'native.py')], check=True)
