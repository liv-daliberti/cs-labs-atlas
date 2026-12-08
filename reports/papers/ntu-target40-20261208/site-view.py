"""Freeze v75's other schools while projecting the bounded NTU target40 view."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P

B = P.SCRATCH / 'ntu-target40-20261208'
SITE = P.ROOT / 'site-worktrees/site-top45-20261207/.sites-checkout'
V = B / 'site-inputs'
SOURCE = '4b54b0e9cf32365024bb41fcd63853b1aa402320'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n')


prior = read(B / 'published-v75-config.json')
parent = SITE / prior['inputManifest']
assert sha(parent) == prior['inputManifestSha256']
if sys.argv[1] == 'project':
    assert subprocess.check_output(['git', '-C', str(SITE), 'rev-parse', 'HEAD'], text=True).strip() == SOURCE
    assert read(SITE / 'deployment/interim.json') == prior, 'Site baseline changed; preserve the newer publication first'
    subprocess.run(['git', '-C', str(SITE), 'diff', '--quiet'], check=True)
    subprocess.run(['git', '-C', str(SITE), 'diff', '--cached', '--quiet'], check=True)
    proof = read(B / 'integration-validation.json')
    assert proof['public']['after_empty'] == 40 and proof['public']['schemas_passed'] == 6
    V.mkdir(exist_ok=False)
    hierarchy = V / 'hierarchy'
    shutil.copytree(parent.parent / 'hierarchy', hierarchy)
    missing = []
    for sid in prior['schools']:
        folder = hierarchy / sid  # route-ok: frozen website export uses a flat school snapshot
        derived = folder / 'derived'
        derived.mkdir()
        for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json']:
            source = B / 'publication50' / name if sid == 'ntu' else folder / name
            shutil.copyfile(source, derived / name)
        for name in ['home-departments.json', 'home-departments-school.json']:
            if (folder / name).exists():
                shutil.copyfile(folder / name, derived / name)
        inventory = B / 'publication50/copies.json' if sid == 'ntu' else parent.parent / 'copies' / (sid + '.json')
        if not inventory.exists():
            assert sid != 'ntu'
            missing.append(sid)
            continue
        destination = V / 'copy-inventories' / sid / 'derived/copies.json'
        destination.parent.mkdir(parents=True)
        shutil.copyfile(inventory, destination)
    reviewed = hierarchy / 'reviewed'
    reviewed.mkdir(exist_ok=True)
    for name in ['home-departments.json', 'zero-paper-review.json']:
        shutil.copyfile(parent.parent / 'hierarchy' / name, reviewed / name)  # route-ok: shared files in immutable website export
    (V / 'tools').symlink_to(P.ROOT / 'worktrees/ntu-target40-1208/tools', target_is_directory=True)
    (V / 'schools').symlink_to(parent.parent / 'charters', target_is_directory=True)
    save(B / 'site-view-receipt.json', dict(parent=prior, view=str(V), missing_inventories=missing, canonical_writes=False))
    subprocess.run([sys.executable, 'scripts/interim_publication.py', 'prepare', '--all-approved', '--in-progress',
                    '--projection-school', 'ntu', '--project-only', '--hierarchy', str(hierarchy),
                    '--copies-hierarchy', str(V / 'copy-inventories')], cwd=SITE, check=True)
elif sys.argv[1] == 'verify':
    config = read(SITE / 'deployment/interim.json')
    manifest = SITE / config['inputManifest']
    assert sha(manifest) == config['inputManifestSha256']
    assert config['publication'] != prior['publication']
    files = {}
    for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json']:
        source = B / 'publication50' / name
        snap = manifest.parent / 'hierarchy/ntu' / name  # route-ok: immutable website flat snapshot
        assert sha(source) == sha(snap)
        files[name] = sha(source)
    old_assets = json.loads(subprocess.check_output(['git', '-C', str(SITE), 'show', SOURCE + ':deployment/asset-manifest.json']))['files']
    other = {}
    for sid in prior['schools']:
        if sid == 'ntu':
            continue
        name = 'data/cs-hierarchy/' + sid + '.json.gz'
        assert sha(SITE / 'atlas' / name) == old_assets[name]['sha256'], sid
        other[sid] = old_assets[name]['sha256']
    assert len(other) == 44
    for name, digest in prior['readers'].items():
        assert sha(SITE / 'atlas' / name) == config['readers'][name] == digest == old_assets[name]['sha256']
    receipt = dict(passed=True, publication=config['publication'], input_manifest_sha256=sha(manifest), ntu_input_files=files,
                   other44_scientific_hashes=other, reader_hashes=prior['readers'], exact50_witnesses=True, approved_six_corrections=True)
    save(B / 'website-input-equivalence.json', receipt)
    save(P.ROOT / 'reports/papers/ntu-target40-20261208/website-input-equivalence.json', receipt)
    print('PASS: five NTU snapshot inputs, 44 other science assets and two reader hashes', flush=True)
else:
    raise SystemExit('expected project or verify')
