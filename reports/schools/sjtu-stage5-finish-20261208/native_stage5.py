"""Freeze and rebuild the two existing finite SJTU identity reviews without canonical writes."""
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
spec = importlib.util.spec_from_file_location('school_web', source / 'tools/school_web.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
import atlas_paths as P
import overlay_root as O
import school_closeout as C

spec = importlib.util.spec_from_file_location(
    'positive_facts', source / 'reports/schools/seu-stage5-close-20261208/positive_facts.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
spec = importlib.util.spec_from_file_location('reconcile_native', Path(__file__).with_name('reconcile_native.py'))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
key = 'sjtu'
out = P.SCRATCH / 'sjtu-stage5-finish-20261208' / ('native-' + os.environ['SLURM_JOB_ID'])
assert not out.exists(), 'Preserve earlier attempts; every restart needs its own output.'
out.mkdir(parents=True)
overlay = out / 'overlay'
specs = C.input_specs(key)
names = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json')
for name in names + ('census-faculty.json',):
    specs[str(P.data(name, key))] = dict(content=True)


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}


before = state()
admitted = out / 'admitted'
admitted.mkdir()
for name in names:
    shutil.copy2(P.data(name, key), admitted / name)
baseline = F.facts(admitted)
(out / 'admitted-positive-facts.json').write_text(
    json.dumps({k: sorted(v) for k, v in baseline.items()}, ensure_ascii=False, indent=2) + '\n')
output_names = names + ('report.md', 'home-departments-school.json', 'census-faculty.json',
                        'collection.json.gz', 'listings.json', 'census-report.md')


def canonical_output_path(name):
    return P.school_part(key, 'derived') / name if name == 'report.md' else P.data(name, key)


preimages = {n: dict(path=str(canonical_output_path(n)),
                     fingerprint=C.fingerprint(canonical_output_path(n))) for n in output_names}
# Seed every other input from the actual canonical filesystem, including unrelated
# scientific changes that another session has not committed. Never claim those edits.
O.build(key, overlay, worktree=P.CODE, main=P.CODE, private=True)
for folder in {O.out_part(overlay, key, 'reviewed', layout=O.layout_of()),
               P.data('census-overrides.json', root=overlay).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
patches = {}
for name in ('census-overrides-school.json', 'pi-publication-lists.json'):
    src = P.reviewed_path(name, key, code=source)
    current = json.loads(P.data(name, key).read_text())
    candidate = json.loads(src.read_text())
    changed = sorted(n for n in set(current) | set(candidate) if current.get(n) != candidate.get(n))
    assert set(changed) == {'李承璋', '王 东'}, (name, changed)
    dst = O.out_part(overlay, key, 'reviewed', layout=O.layout_of()) / name
    assert overlay.resolve() in dst.resolve().parents and not dst.is_symlink()
    shutil.copy2(src, dst)
    patches[name] = dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(), changed_people=changed)
assert state() == before, 'Canonical scientific inputs changed while freezing.'
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
           CS_ATLAS_SCHOOL_CONFIGS=str(source / 'schools'))
prefix = 'import runpy;runpy.run_path(' + repr(str(source / 'tools/school_web.py')) + ',run_name="trusted_bootstrap");'


def child(code, *args):
    subprocess.run([sys.executable, '-I', '-u', '-c', prefix + code, *map(str, args)], env=env, check=True)


child("from pathlib import Path;import atlas_paths as P,sys;r=Path(sys.argv[1]).resolve();"
      "assert all(r in P.data(n,'sjtu').resolve().parents for n in "
      "('pis.json','students.json','lab_papers.jsonl.gz','census-faculty.json','audit-identity.json'));"
      "print('PRIVATE_SJTU_ROUTES_VERIFIED')", overlay)
# This finite contract repair adds no census admission, identifier, alias, faculty
# interval or home. Preserve the exact existing admitted census and homes as inputs.
# The earlier pre-step attempt is retained as native-32790735: rebuilding the census
# from broader unresolved raw profiles would be unrelated stage-two research.
seal = dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
            canonical_inputs=before, private_patches=patches, overlay=str(overlay),
            canonical_output_preimages=preimages,
            baseline_fact_counts={k: len(v) for k, v in baseline.items()},
            census_policy='Exact unchanged admitted census and homes; no census-affecting source change',
            reconciliation_approval_receipts=R.APPROVALS,
            started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(out / 'input-seal.json').write_text(json.dumps(seal, ensure_ascii=False, indent=2) + '\n')
# This is only a source-class frame, not a signed audit or a completion claim.
child("import json,sys;from pathlib import Path;import stage_audit as A;"
      "p=A.population('sjtu','identity');Path(sys.argv[1]).write_text(json.dumps("
      "{k:{'fingerprint':v[0],'facts':v[1]}for k,v in p.items()},ensure_ascii=False,indent=2)+'\\n')",
      out / 'identity-source-frame.json')
print('FROZEN_SOURCE_FRAME', out / 'identity-source-frame.json', flush=True)
child("import runpy,sys;sys.argv=[sys.argv[1],'sjtu'];runpy.run_path(sys.argv[0],run_name='__main__')",
      source / 'tools/pi_hierarchy.py')
folder = O.out_part(overlay, key, 'derived', layout=O.layout_of())
actual = F.facts(folder)
missing = {k: sorted(v - actual[k]) for k, v in baseline.items() if v - actual[k]}
preservation = dict(all_admitted_facts_preserved=not missing,
                    before={k: len(v) for k, v in baseline.items()},
                    after={k: len(v) for k, v in actual.items()}, missing=missing)
(out / 'preservation.json').write_text(json.dumps(preservation, ensure_ascii=False, indent=2) + '\n')
child("import json,sys;from pathlib import Path;import atlas_paths as P,school_closeout as C;"
      "names=json.loads(sys.argv[2]);paths={n:P.school_part('sjtu','derived')/n if n=='report.md' "
      "else P.data(n,'sjtu')for n in names};Path(sys.argv[1]).write_text(json.dumps("
      "{n:dict(path=str(p),fingerprint=C.fingerprint(p))for n,p in paths.items()},indent=2)+'\\n')",
      out / 'native-output-manifest.json', json.dumps(output_names))
child("import json,sys;from pathlib import Path;import stage_gate as G;"
      "g={str(i):G.evaluate('sjtu',str(i))for i in range(6)};"
      "Path(sys.argv[1]).write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');"
      "print('GATES',{i:(v['gate'],v['open'])for i,v in g.items()})", out / 'gates.json')
reconciled = R.reconcile(out, output_dir=out)
after = state()
changed = [p for p in before if before[p] != after[p]]
receipt = dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
               canonical_unchanged=not changed, changed_inputs=changed,
               all_admitted_facts_preserved=not missing, overlay=str(overlay),
               literal_native_facts_preserved=not missing,
               all_valid_admitted_facts_preserved=reconciled['all_valid_admitted_facts_preserved'],
               prior_observations_archived=reconciled['prior_observations_archived'],
               unexplained_missing=reconciled['unexplained_missing'],
               reconciliation_sha256=R.sha(out / 'reconciliation.json'),
               complete_native_outputs=json.loads((out / 'native-output-manifest.json').read_text()),
               finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
               canonical_promotion=False, acceptance_status='Private native finished; final independent current identity audit pending')
(out / 'output-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
assert not changed, changed
assert reconciled['all_valid_admitted_facts_preserved'] and not reconciled['unexplained_missing']
gates = json.loads((out / 'gates.json').read_text())
other = {i: [s for s in g.get('unwaived_items', g.get('items', []))
             if not (i == '5' and s.startswith(('identity audit stale:', 'identity audit missing:')))]
         for i, g in gates.items()}
assert not any(other.values()), other
(out / 'ready-for-final-identity-review.json').write_text(json.dumps(dict(
    school=key, source_batch_complete=True, canonical_unchanged=True,
    all_admitted_facts_preserved=not missing, literal_native_facts_preserved=not missing,
    all_valid_admitted_facts_preserved=True, prior_observations_archived=True,
    unexplained_missing={}, reconciliation_sha256=R.sha(out / 'reconciliation.json'),
    no_non_audit_gate_findings=True,
    overlay=str(overlay), native_producer_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT']), indent=2) + '\n')
print('SJTU_NATIVE_FINISHED_READY_FOR_INDEPENDENT_CURRENT_AUDIT', out, flush=True)
