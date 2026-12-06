"""Plan/apply NYU's frozen passing candidate after reviewed-source integration."""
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
action = parser.add_mutually_exclusive_group(required=True)
action.add_argument('--plan', action='store_true')
action.add_argument('--apply', action='store_true')
args = parser.parse_args()
assert P.overlay_main() is None
plan_path = Path(__file__).with_name('final-frozen-promotion-plan.json')
plan = json.loads(plan_path.read_text())
bundle = Path(plan['native_bundle'])
out = P.SCRATCH / 'first40-stage05-20261203' / 'promotion-nyu-final-1206'
out.mkdir(exist_ok=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


assert plan['all_0_to_5_pass']
for item in plan['immutable_receipts'].values():
    assert sha(item['path']) == item['sha256'], item['path']
gates = json.loads((bundle / 'gates.json').read_text())
preserved = json.loads((bundle / 'preservation.json').read_text())
assert all(gates['gates'][str(i)]['gate'] == 'pass' for i in range(6))
assert preserved['canonical_unchanged'] and not preserved['changed_canonical_inputs']
assert preserved['all_admitted_facts_preserved']
assert not any(item['missing'] for item in preserved['preservation'].values())
runtime = plan['runtime_equivalence_guard']
for tree, expected in [('tools', runtime['tools_tree']), ('schools/nyu.toml', runtime['nyu_charter_blob'])]:
    actual = subprocess.check_output(['git', 'rev-parse', 'HEAD:' + tree], text=True).strip()
    assert actual == expected, ('Native code/charter changed; replay required', tree)
reviewed = {}
for name, item in plan['reviewed_sources_to_integrate_through_git'].items():
    target = P.data(name, 'nyu')
    assert sha(target) == item['required_sha256'], ('Reviewed source not integrated', name)
    reviewed[str(target)] = item['required_sha256']
seal = json.loads((bundle / 'input-seal.json').read_text())
specs = C.input_specs('nyu')
for filename, original in seal['canonical_inputs'].items():
    path = Path(filename)
    if path.name == 'nyu.toml' and 'atlas-code-' in filename:
        path = P.SCHOOL_CONFIGS / path.name
    content = specs.get(str(path), {}).get('content', 'sha256' in (original or {}))
    actual = C.fingerprint(path, content)
    if str(path) in reviewed:
        assert actual and actual.get('sha256') == reviewed[str(path)]
    else:
        assert actual == original, ('Canonical input changed since native validation', path)
rows = []
raw = plan['raw_data_change']
rows.append(dict(name=raw['name'], source=raw['source'], target=str(P.data(raw['name'], 'nyu')),
                 before=raw['before_sha256'], after=raw['after_sha256']))
for item in plan['five_native_package_outputs']:
    rows.append(dict(name=item['name'], source=item['source'], target=str(P.data(item['name'], 'nyu')),
                     before=item['before_sha256'], after=item['required_after_sha256']))
for row in rows:
    assert sha(row['source']) == row['after'], ('Frozen source changed', row['name'])
    assert sha(row['target']) == row['before'], ('Canonical package changed', row['name'])
checks = dict(source_plan_sha256=sha(plan_path), reviewed_sources=reviewed,
              native_commit=plan['source_and_audit_commit'], native_job=plan['native_job'],
              tools_tree=runtime['tools_tree'], nyu_charter_blob=runtime['nyu_charter_blob'])
dest = out / ('applied.json' if args.apply else 'plan.json')
assert not dest.exists(), dest
if args.apply:
    frozen = json.loads((out / 'plan.json').read_text())
    assert rows == frozen['rows'] and checks == frozen['checks'], 'Delivery plan changed'
    # Make every backup before replacing the first destination.
    for row in rows:
        backup = out / 'before' / row['name']
        assert not backup.exists()
        backup.parent.mkdir(exist_ok=True)
        shutil.copy2(row['target'], backup)
        assert sha(backup) == row['before']
    for row in rows:
        target = Path(row['target'])
        assert sha(target) == row['before']
        temporary = target.with_name(target.name + '.nyu-stage5-delivery')
        assert not temporary.exists()
        shutil.copyfile(row['source'], temporary)
        assert sha(temporary) == row['after']
        temporary.replace(target)
        assert sha(target) == row['after']
dest.write_text(json.dumps(dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                                applied=args.apply, rows=rows, checks=checks), indent=2) + '\n')
print(dest)
