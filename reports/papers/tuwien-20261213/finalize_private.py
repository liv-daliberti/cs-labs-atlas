"""Install reviewed inputs in an isolated replay; preserve canonical owner files."""
import hashlib
import json
import os
import shutil
import sqlite3
from pathlib import Path

import atlas_paths as P


root = Path(os.environ['TU_RUN_ROOT'])
private = Path(os.environ['TU_PRIVATE_ROOT']).resolve()
worktree = Path(os.environ['TU_WORKTREE'])
facts = json.loads((root / 'independent-dates/dated-gap-year-source-facts.json').read_text())


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    assert not path.is_symlink(), path
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n')


gap_path = P.reviewed_path('gap-year-evidence.json', 'tuwien', code=worktree)
gaps = json.loads(gap_path.read_text())
overrides_path = P.data('census-overrides-school.json', 'tuwien')
assert overrides_path.resolve().is_relative_to(private)
overrides = json.loads(overrides_path.read_text())
for source in facts['approved_single_year_proofs']:
    name, year = source['pi'], source['year']
    proof = {k: v for k, v in source.items() if k not in {'pi', 'year', 'local_original', 'verdict'}}
    proof.update(reviewed_by='codex-tuwien-1213', reviewed_on='2026-12-13',
                 independently_reviewed_by=facts['reviewed_by'])
    entry = gaps.setdefault(name, {})
    entry.setdefault('evidence', {})[str(year)] = proof
    entry['gap_years'] = sorted(set(entry.get('gap_years', [])) | {year})
    entry['closed'] = True
    entry['why'] = 'Exact dated qualified faculty-role points close these years only; no employment interval inferred.'
    prior = overrides.setdefault(name, {}).setdefault('year_proofs', [])
    prior[:] = [p for p in prior if p.get('supported_role_year') != year]
    prior.append(proof)
write_json(gap_path, gaps)
write_json(overrides_path, overrides)
for name in ['gap-year-evidence.json', 'pi-basis-evidence.json', 'faculty-periods.json',
             'post-snapshot-works.json', 'identity-bindings-school.json']:
    destination = P.data_w(name, 'tuwien')
    assert destination.resolve().is_relative_to(private), destination
    if destination.is_symlink():
        destination.unlink()
    shutil.copy2(P.reviewed_path(name, 'tuwien', code=worktree), destination)

# The author-query database and DBLP originals are retained wholesale. SQLite
# backup preserves a coherent database without querying providers again.
source_env = dict(os.environ, CS_ATLAS_CODE=str(root / 'private'),
                  CS_ATLAS_HIERARCHY=str(root / 'private/hierarchy'),
                  CS_ATLAS_SCHOOLS_TREE=str(root / 'private/school-data'))
import subprocess

for name in ['pi-works.sqlite', 'dblp-dump-persons-school.json.gz', 'dblp-dump-pages-school.json.gz']:
    code = 'import atlas_paths as P; print(P.data(' + repr(name) + ', "tuwien"))'
    source = Path(subprocess.check_output([os.environ['CS_ATLAS_PY'], '-c', code], env=source_env, text=True).strip())
    destination = P.data_w(name, 'tuwien')
    assert destination.resolve().is_relative_to(private)
    if destination.is_symlink():
        destination.unlink()
    if name.endswith('.sqlite'):
        with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
            src.backup(dst)
    else:
        shutil.copy2(source, destination)

capsule = root / 'independent-stage3/sealed-source-facts-v1/captures-tuwien.sqlite'
destination = P.data_w('labpage-captures.sqlite', 'tuwien')
destination.parent.mkdir(parents=True, exist_ok=True)
assert not destination.is_symlink()
with sqlite3.connect(capsule.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
    src.backup(dst)
manifest = {}
for name in ['gap-year-evidence.json', 'pi-basis-evidence.json', 'faculty-periods.json',
             'post-snapshot-works.json', 'identity-bindings-school.json', 'census-overrides-school.json']:
    path = P.data(name, 'tuwien')
    manifest[name] = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
write_json(root / 'report/final-private-inputs.json', manifest)
print(json.dumps(manifest, indent=2))
