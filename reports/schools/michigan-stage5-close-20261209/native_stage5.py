"""Build one sealed Michigan repair batch privately, preserving canonical inputs.

Requires completed source research and independent pre-review. This command
neither draws an audit nor installs its outputs or changes the canonical store.
Literal differences remain findings until separately reconciled and reviewed.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import evidence_store as E
import overlay_root as O
import school_closeout as C

facts = runpy.run_path(str(source / 'reports/schools/seu-stage5-close-20261208/positive_facts.py'))['facts']
cache_verify = runpy.run_path(str(Path(__file__).with_name('cache_preservation.py')))['verify_receipt']
key = 'michigan'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--website-checkpoint-approval', type=Path)
parser.add_argument('--website-checkpoint-approval-sha256')
args = parser.parse_args()
assert bool(args.website_checkpoint_approval) == bool(args.website_checkpoint_approval_sha256)
task = P.SCRATCH / 'michigan-stage5-close-20261209'
board_path = source / 'reports/schools/michigan-stage5-close-20261209/repair-board.json'
board = json.loads(board_path.read_text())
sealer = runpy.run_path(str(Path(__file__).with_name('seal_private_plan.py')))
sealer['verify_runtime'](board['runtime_sha256'], source)
reviewed_plan = json.loads(sealer['check_ref'](board['source_plan']).read_text())
sealer['check_approved'](reviewed_plan)
assert board['scientific_operations_sha256'] == reviewed_plan['scientific_operations_sha256']
assert board['source_cases'] == reviewed_plan['source_cases']
assert board['independent_source_review'] == reviewed_plan['independent_source_review']
assert board['school'] == key and board['all84_source_cases_researched']
assert len(board['source_cases']) == 84 and len({c['person'] for c in board['source_cases']}) == 84
assert all(c['status'] == 'resolved' for c in board['source_cases'])


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


for receipt in board['receipts']:
    assert sha(receipt['path']) == receipt['sha256'], receipt
assert board['independent_source_review']['reviewer'] not in board['source_workers']
assert board['independent_source_review']['verdict'] == 'pass'
store_ref = board['private_store']
assert sha(store_ref['path']) == store_ref['sha256']
stores = Path(store_ref['path']).parent.parent
assert E.store_path(key, stores).resolve() == Path(store_ref['path']).resolve()
cache = board['private_cache_receipt']
assert sha(cache['path']) == cache['sha256']
cache_verification = cache_verify(cache['path'])
cache_receipt = json.loads(Path(cache['path']).read_text())
assert not cache_receipt['by_name_additions']
out = task / ('native-' + os.environ['SLURM_JOB_ID'])
assert not out.exists(), 'Preserve previous runs; use a new version for any changed scientific input.'
out.mkdir()
overlay = out / 'overlay'
shutil.copy2(board_path, out / 'repair-board.json')


def write(name, value):
    with (out / name).open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


specs = C.input_specs(key)
names = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
         'report.json', 'census-faculty.json', 'deep-gap-evidence.json')
for name in names:
    specs[str(P.data(name, key))] = dict(content=True)
specs[str(E.store_path(key))] = dict(content=True)


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}


before = state()
output_names = names + ('report.md', 'home-departments-school.json', 'collection.json.gz',
                        'listings.json', 'census-report.md', 'dblp-dump-persons-school.json.gz',
                        'dblp-dump-pages-school.json.gz')


def output_path(name):
    return P.school_part(key, 'derived') / name if name == 'report.md' else P.data(name, key)


preimages = {n: dict(path=str(output_path(n)), fingerprint=C.fingerprint(output_path(n))) for n in output_names}
admitted = out / 'admitted'
admitted.mkdir()
for name in names:
    shutil.copy2(P.data(name, key), admitted / name)
baseline = facts(admitted)
write('admitted-positive-facts.json', {k: sorted(v) for k, v in baseline.items()})
O.build(key, overlay, worktree=P.CODE, private=True)
for folder in {O.out_part(overlay, key, 'reviewed', layout=O.layout_of()), P.data('census-overrides.json', root=overlay).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
E.sync(key, overlay, stores)
if E.shared_of(key) == 'store':
    E.sync_shared(key, overlay, stores)
assert not E.check_view(key, root=overlay, stores_dir=stores), 'Private export must match its store'
for name, expected in board['private_reviewed_sha256'].items():
    assert sha(P.reviewed_path(name, key, code=overlay)) == expected, name
reviewed_paths = [P.reviewed_path(name, key, code=overlay) for name in board['private_reviewed_sha256']]
reviewed_paths += [P.data(name, root=overlay) for name in E.shared_texts(key, overlay, stores)]
assert all(overlay.resolve() in path.resolve().parents and not path.is_symlink() for path in reviewed_paths)
private_reviewed_inputs = {str(path): sha(path) for path in reviewed_paths}
for label in ('persons', 'pages'):
    ref = cache_receipt['prepared_outputs'][label]
    assert sha(ref['path']) == ref['sha256']
    destination = sealer['private_data'](Path(ref['path']).name, key, overlay)
    assert overlay.resolve() in destination.resolve().parents and not destination.is_symlink()
    shutil.copy2(ref['path'], destination)
assert state() == before, 'Canonical inputs changed while freezing'
consumed_raw_before = sealer['raw_inputs'](overlay, cache_receipt['prepared_outputs'])
write('consumed-raw-inputs.json', consumed_raw_before)
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
           CS_ATLAS_SCHOOL_CONFIGS=str(source / 'schools'), CS_ATLAS_EVIDENCE_DIR=str(stores))
prefix = 'import runpy;runpy.run_path(' + repr(str(source / 'tools/school_web.py')) + ',run_name="trusted_school_web_bootstrap");'


def child(code, *args):
    subprocess.run([sys.executable, '-I', '-u', '-c', prefix + code, *map(str, args)], env=env, check=True)


child("from pathlib import Path;import atlas_paths as P,sys;r=Path(sys.argv[1]).resolve();assert all(r in P.data(n,'michigan').resolve().parents for n in ('pis.json','students.json','lab_papers.jsonl.gz','census-faculty.json','identity-bindings-school.json'));print('PRIVATE_MICHIGAN_ROUTES_VERIFIED')", overlay)
checkpoint = None
if args.website_checkpoint_approval:
    checkpoint_helper = runpy.run_path(str(Path(__file__).with_name('website_checkpoint.py')))
    approval = dict(path=str(args.website_checkpoint_approval.resolve()), sha256=args.website_checkpoint_approval_sha256)
    checkpoint = checkpoint_helper['verify'](approval, board, consumed_raw_before, source)
    base = Path(checkpoint['base_candidate'])
    assert json.loads((base / 'admitted-positive-facts.json').read_text()) == {k: sorted(v) for k, v in baseline.items()}
    prior_outputs = json.loads((base / 'native-output-manifest.json').read_text())
    assert set(prior_outputs) == set(output_names)
    for name, item in prior_outputs.items():
        target = (sealer['private_data'](name, key, overlay) if name != 'report.md'
                  else sealer['private_data']('pis.json', key, overlay).parent / name)
        assert overlay.resolve() in target.absolute().parents
        if item['fingerprint'] is None:
            assert not target.exists(), 'Checkpoint cannot delete a scientific output'
            continue
        if target.is_symlink():
            target.unlink()
        target.parent.mkdir(parents=True, exist_ok=True)
        # These bytes are verified materialized outputs of this checkpoint.
        # Keep original builtAt/provenance in their contents; use the actual
        # copy time so file-age checks measure this materialization correctly.
        shutil.copyfile(item['path'], target)
        assert C.fingerprint(target) == item['fingerprint']
    write('website-metadata-checkpoint.json', checkpoint)
    print('MICHIGAN_WEBSITE_METADATA_CHECKPOINT_REUSED', checkpoint['original_scientific_producer_commit'], flush=True)
else:
    for tool in ('census_build.py', 'home_departments_school.py'):
        child("import runpy,sys;sys.argv=[sys.argv[1],'michigan'];runpy.run_path(sys.argv[0],run_name='__main__')", source / 'tools' / tool)
write('input-seal.json', dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before,
                            private_store=store_ref, private_cache_receipt=cache, cache_verification=cache_verification,
                            private_reviewed_sha256=board['private_reviewed_sha256'], overlay=str(overlay),
                            consumed_private_reviewed_sha256=private_reviewed_inputs,
                            canonical_output_preimages=preimages, repair_board_sha256=sha(board_path),
                            consumed_raw_inputs_sha256=sha(out / 'consumed-raw-inputs.json'),
                            baseline_fact_counts={k: len(v) for k, v in baseline.items()},
                            started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                            **({'website_metadata_checkpoint': dict(path=str(out / 'website-metadata-checkpoint.json'),
                                                                    sha256=sha(out / 'website-metadata-checkpoint.json'))} if checkpoint else {})))
if checkpoint is None:
    child("import runpy,sys;sys.argv=[sys.argv[1],'michigan'];runpy.run_path(sys.argv[0],run_name='__main__')", source / 'tools/pi_hierarchy.py')
child("import json,sys;from pathlib import Path;import atlas_paths as P,school_closeout as C;names=json.loads(sys.argv[2]);paths={n:P.school_part('michigan','derived')/n if n=='report.md' else P.data(n,'michigan')for n in names};out={n:dict(path=str(p),fingerprint=C.fingerprint(p))for n,p in paths.items()};Path(sys.argv[1]).write_text(json.dumps(out,indent=2)+'\\n')", out / 'native-output-manifest.json', json.dumps(output_names))
child("import json,sys;from pathlib import Path;import stage_gate as G;g={str(i):G.evaluate('michigan',str(i))for i in range(6)};Path(sys.argv[1]).write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');print('GATES',{i:(v['gate'],len(v.get('unwaived_items',v.get('items',[]))))for i,v in g.items()})", out / 'gates.json')
folder = O.out_part(overlay, key, 'derived', layout=O.layout_of())
actual = facts(folder)
missing = {k: sorted(v - actual[k]) for k, v in baseline.items() if v - actual[k]}
write('preservation.json', dict(all_admitted_facts_preserved=not missing,
                                before={k: len(v) for k, v in baseline.items()},
                                after={k: len(v) for k, v in actual.items()}, missing=missing))
after = state()
assert sealer['raw_inputs'](overlay, cache_receipt['prepared_outputs']) == consumed_raw_before, 'Consumed private raw inputs changed during native build'
changed = [p for p in before if before[p] != after[p]]
assert sha(store_ref['path']) == store_ref['sha256'], 'Private source store changed during build'
assert {str(path): sha(path) for path in reviewed_paths} == private_reviewed_inputs, 'Consumed private reviewed inputs changed during native build'
write('output-receipt.json', dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
                                 canonical_unchanged=not changed, changed_inputs=changed,
                                 all_admitted_facts_preserved=not missing, canonical_promotion=False,
                                 complete_native_outputs=json.loads((out / 'native-output-manifest.json').read_text()),
                                 finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                                 acceptance_status='Independent final identity/new-claim review and exact correction reconciliation remain required.'))
assert not changed, changed
print('MICHIGAN_PRIVATE_NATIVE_FINISHED', out, 'literal_missing_classes', list(missing), flush=True)
