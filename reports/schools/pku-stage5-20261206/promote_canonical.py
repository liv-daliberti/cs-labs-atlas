"""Guard and deliberately copy the ten reviewed PKU native artifacts."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import atlas_paths as P
import school_closeout as C

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--apply', action='store_true')
args = parser.parse_args()
repo = Path(__file__).resolve().parents[3]
folder = Path(__file__).parent
plan_path = folder / 'root-final-corrected19-promotion-plan-v2.json'
assert hashlib.sha256(plan_path.read_bytes()).hexdigest() == 'b4d587256b3e65260e490f9eccf50694e5a695f5ee7e077e81365421fdbf26af'
plan = json.loads(plan_path.read_text())
out = P.SCRATCH / 'first40-stage05-20261203/promotion-pku-final-1207'
out.mkdir(exist_ok=True)


def sha(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


assert P.overlay_main() is None
assert not subprocess.check_output(['git', '-C', str(repo), 'diff', '--name-only', plan['native_code_commit'], 'HEAD', '--', 'tools'], text=True).strip(), 'Native tools changed'
for path, digest in plan['verification_files'].items():
    assert sha(path) == digest, path
verification = json.loads((folder / 'final-native-verification.json').read_text())
assert verification['actual_gates0_through5'] == {str(i): 0 for i in range(6)}
assert verification['all_original_admitted_facts_preserved'] and verification['all_latest6111_positive_facts_preserved']
for relative, digest in plan['frozen_reviewed_file_hashes'].items():
    assert sha(repo / relative) == digest, ('Integrated branch source mismatch', relative)
    if args.apply:
        assert sha(P.CODE / relative) == digest, ('Canonical reviewed source not yet landed', relative)
amended = {Path(p).name for p in plan['scientific_source_paths']}
for path, before in plan['canonical_inputs'].items():
    actual = Path(path)
    if path.startswith(('/tmp/atlas-code-', '/dev/shm/atlas-code-')) and path.endswith('/schools/pku.toml'):
        actual = P.SCHOOL_CONFIGS / 'pku.toml'
    if args.apply and actual.name in amended and '/reviewed/' in path:
        relative = 'hierarchy/pku/reviewed/' + actual.name
        assert sha(actual) == plan['frozen_reviewed_file_hashes'][relative]
    else:
        assert C.fingerprint(actual, 'sha256' in (before or {})) == before, ('Canonical input changed', path)
for row in plan['planned_copies']:
    assert str(P.data(row['name'], 'pku')) == row['target'], row['name']
    assert sha(row['source']) == row['sha256'], row['source']
    assert C.fingerprint(row['target'], True) == row['target_preimage_fingerprint'], row['target']
assert len(plan['planned_copies']) == 10
if args.apply:
    subprocess.run([str(repo / 'bin/atlas'), 'task', 'land-lock', 'check'], check=True)
    assert not (out / 'applied.json').exists(), 'Prior delivery is immutable'
    # Finish every backup before replacing any canonical file.
    for row in plan['planned_copies']:
        backup = out / 'before' / row['name']
        assert not backup.exists(), backup
        backup.parent.mkdir(parents=True, exist_ok=True)
        if Path(row['target']).is_file():
            shutil.copy2(row['target'], backup)
            assert sha(backup) == row['target_preimage_sha256']
    for row in plan['planned_copies']:
        assert sha(row['source']) == row['sha256'] and sha(row['target']) == row['target_preimage_sha256']
        target = Path(row['target'])
        temporary = target.with_name(target.name + '.pku-stage5-delivery')
        assert not temporary.exists(), temporary
        shutil.copyfile(row['source'], temporary)
        temporary.replace(target)
        assert sha(target) == row['sha256']
receipt = dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), applied=args.apply,
               source_commit=subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip(),
               plan_sha256=sha(plan_path), rows=plan['planned_copies'],
               exact_reviewed_files=plan['frozen_reviewed_file_hashes'],
               all_original_and_latest_positive_facts_preserved_by_exact_package=True)
destination = out / ('applied.json' if args.apply else 'plan.json')
assert not destination.exists(), destination
destination.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(destination, flush=True)
