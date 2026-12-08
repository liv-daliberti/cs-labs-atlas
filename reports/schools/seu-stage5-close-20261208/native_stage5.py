"""Build the complete source-reviewed Southeast University batch before the final independent identity audit."""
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

spec = importlib.util.spec_from_file_location('positive_facts', source / 'reports/schools/seu-stage5-close-20261208/positive_facts.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
spec = importlib.util.spec_from_file_location('cache_preservation', source / 'reports/schools/seu-stage5-close-20261208/cache_preservation.py')
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)
key = 'seu'
out = P.SCRATCH / 'seu-stage5-close-20261208' / ('broad-native-' + os.environ['SLURM_JOB_ID'])
assert not out.exists(), 'Retain each run; a restart requires an explicitly versioned output.'
out.mkdir(parents=True)
overlay = out / 'overlay'
board_path = source / 'reports/schools/seu-stage5-close-20261208/repair-board.json'
board = json.loads(board_path.read_text())
assert board['all_source_cases_researched'], 'Finish the complete broad source research batch before building or auditing'
assert all(c['status'] == 'resolved' for c in board['source_cases'])
for c in board['source_cases']:
    for receipt in c['receipts']:
        assert hashlib.sha256(Path(receipt['path']).read_bytes()).hexdigest() == receipt['sha256']
specs = C.input_specs(key)
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json', 'census-faculty.json'):
    specs[str(P.data(name, key))] = dict(content=True)

def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}

before = state()
output_names = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json',
                'report.md', 'home-departments-school.json', 'census-faculty.json', 'collection.json.gz',
                'listings.json', 'census-report.md', K.CACHE_NAME)


def output_path(name):
    return P.school_part(key, 'derived') / name if name == 'report.md' else P.data(name, key)


output_preimages = {n: dict(path=str(output_path(n)), fingerprint=C.fingerprint(output_path(n))) for n in output_names}
admitted = out / 'admitted'
admitted.mkdir()
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
    shutil.copy2(P.data(name, key), admitted / name)
baseline = F.facts(admitted)
(out / 'admitted-positive-facts.json').write_text(json.dumps({k: sorted(v) for k, v in baseline.items()}, ensure_ascii=False, indent=2) + '\n')
O.build(key, overlay, worktree=P.CODE, private=True)
for folder in {O.out_part(overlay, key, 'reviewed', layout=O.layout_of()), P.data('census-overrides.json', root=overlay).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
patches = {}
allowed = set(board['allowed_changed_people'])
for name in ('census-overrides-school.json', 'identity-bindings-school.json', 'pi-publication-lists.json', 'lab-coverage-reasons.json'):
    src = P.data(name, key, root=source, layout='split')
    current_path = P.data(name, key)
    current = json.loads(current_path.read_text()) if current_path.exists() else {}
    candidate = json.loads(src.read_text())
    changed = sorted(n for n in set(current) | set(candidate) if current.get(n) != candidate.get(n))
    assert set(changed) <= allowed, (name, changed)
    dst = O.out_part(overlay, key, 'reviewed', layout=O.layout_of()) / name
    assert overlay.resolve() in dst.resolve().parents and not dst.is_symlink()
    shutil.copy2(src, dst)
    patches[name] = dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(), changed_people=changed)
cache_review_path = source / 'reports/schools/seu-stage5-close-20261208/dblp-materialization.json'
cache_review = json.loads(cache_review_path.read_text())
for ref in (cache_review['packet'], cache_review['delta']):
    assert hashlib.sha256(Path(ref['path']).read_bytes()).hexdigest() == ref['sha256']
cache_before = P.data(K.CACHE_NAME, key)
assert hashlib.sha256(cache_before.read_bytes()).hexdigest() == cache_review['canonical_before_sha256']
cache_check = K.verify(cache_before, Path(cache_review['packet']['path']), Path(cache_review['delta']['path']))
cache_dst = O.out_part(overlay, key, 'raw', layout=O.layout_of()) / K.CACHE_NAME
assert overlay.resolve() in cache_dst.resolve().parents and not cache_dst.is_symlink()
shutil.copy2(cache_review['packet']['path'], cache_dst)
cache_patch = dict(logical_name=K.CACHE_NAME, packet=cache_review['packet'], delta=cache_review['delta'],
                   review_sha256=hashlib.sha256(cache_review_path.read_bytes()).hexdigest(),
                   private_sha256=hashlib.sha256(cache_dst.read_bytes()).hexdigest(), preservation=cache_check)
homes = P.data('audit-homes.json', key, root=source, layout='split')
home_audit = json.loads(homes.read_text())
assert home_audit['reviewer'] != home_audit['worker'] and len(home_audit['sample']) == 50
assert all(v['verdict'] == 'pass' for v in home_audit['verdicts'])
home_dst = O.out_part(overlay, key, 'reviewed', layout=O.layout_of()) / 'audit-homes.json'
shutil.copy2(homes, home_dst)
patches['audit-homes.json'] = dict(sha256=hashlib.sha256(homes.read_bytes()).hexdigest(), audit_only=True)
assert state() == before, 'Canonical inputs changed while freezing'
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
           CS_ATLAS_SCHOOL_CONFIGS=str(source / 'schools'))
bootstrap = source / 'tools/school_web.py'
prefix = 'import runpy;runpy.run_path(' + repr(str(bootstrap)) + ',run_name="trusted_school_web_bootstrap");'


def child(code, *args):
    subprocess.run([sys.executable, '-I', '-u', '-c', prefix + code, *map(str, args)], env=env, check=True)


child("from pathlib import Path;import atlas_paths as P,sys;r=Path(sys.argv[1]).resolve();assert all(r in P.data(n,'seu').resolve().parents for n in ('pis.json','students.json','lab_papers.jsonl.gz','census-faculty.json','audit-identity.json'));print('PRIVATE_SEU_ROUTES_VERIFIED')", overlay)
for tool in ('census_build.py', 'home_departments_school.py'):
    child("import runpy,sys;sys.argv=[sys.argv[1],'seu'];runpy.run_path(sys.argv[0],run_name='__main__')", source / 'tools' / tool)
child("import stage_audit as A;items,counts=A.findings('seu','identity');print('PENDING_CURRENT_IDENTITY_AUDIT',items,counts)")
seal = dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before, private_cache_patch=cache_patch,
            private_patches_pending_current_independent_audit=patches, overlay=str(overlay), independent_homes_audit_sha256=hashlib.sha256(home_dst.read_bytes()).hexdigest(), repair_board_sha256=hashlib.sha256(board_path.read_bytes()).hexdigest(),
            canonical_output_preimages=output_preimages,
            baseline_fact_counts={k: len(v) for k, v in baseline.items()}, started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(out / 'input-seal.json').write_text(json.dumps(seal, ensure_ascii=False, indent=2) + '\n')
child("import runpy,sys;sys.argv=[sys.argv[1],'seu'];runpy.run_path(sys.argv[0],run_name='__main__')", source / 'tools/pi_hierarchy.py')
child("import json,sys;from pathlib import Path;import atlas_paths as P,school_closeout as C;names=json.loads(sys.argv[2]);paths={n:P.school_part('seu','derived')/n if n=='report.md' else P.data(n,'seu')for n in names};out={n:dict(path=str(p),fingerprint=C.fingerprint(p))for n,p in paths.items()};Path(sys.argv[1]).write_text(json.dumps(out,indent=2)+'\\n')", out / 'native-output-manifest.json', json.dumps(output_names))
child("import json,sys;from pathlib import Path;import stage_gate as G;g={str(i):G.evaluate('seu',str(i))for i in range(6)};Path(sys.argv[1]).write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');print('GATES',{i:(v['gate'],len(v.get('unwaived_items',v.get('items',[]))))for i,v in g.items()})", out / 'gates.json')
folder = O.out_part(overlay, key, 'derived', layout=O.layout_of())
actual = F.facts(folder)
missing = {k: sorted(v - actual[k]) for k, v in baseline.items() if v - actual[k]}
preservation = dict(all_admitted_facts_preserved=not missing, before={k: len(v) for k, v in baseline.items()},
                    after={k: len(v) for k, v in actual.items()}, missing=missing)
(out / 'preservation.json').write_text(json.dumps(preservation, ensure_ascii=False, indent=2) + '\n')
after = state()
changed = [p for p in before if before[p] != after[p]]
receipt = dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_unchanged=not changed,
               changed_inputs=changed, all_admitted_facts_preserved=not missing,
               outputs={n: C.fingerprint(folder / n) for n in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json')},
               complete_native_outputs=json.loads((out / 'native-output-manifest.json').read_text()),
               finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), canonical_promotion=False, acceptance_status='Full source batch built; final independent current identity review remains pending')
(out / 'output-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
assert not changed, changed
assert not missing, 'Preservation findings require individual review before any promotion'
print('SEU_BROAD_SOURCE_BATCH_NATIVE_FINISHED', out, flush=True)

gates = json.loads((out / 'gates.json').read_text())
pending_classes = {'2': ('excluded_unresolved',), '3': ('homes', 'websites'), '5': ('identity',)}


def pending_audit(stage, finding):
    return any(finding.startswith(cls + ' audit ' + status + ':')
               for cls in pending_classes.get(stage, ()) for status in ('missing', 'stale'))


non_audit_findings = {i: [x for x in g.get('unwaived_items', g.get('items', [])) if not pending_audit(i, x)] for i, g in gates.items()}
pending = {i: [x for x in g.get('unwaived_items', g.get('items', [])) if pending_audit(i, x)] for i, g in gates.items()}
(out / 'pending-audits.json').write_text(json.dumps(pending, ensure_ascii=False, indent=2) + '\n')
(out / 'non-audit-findings.json').write_text(json.dumps(non_audit_findings, ensure_ascii=False, indent=2) + '\n')
if any(non_audit_findings.values()):
    print('SOURCE_GATES_REMAIN_OPEN_NO_AUDIT_DRAW', non_audit_findings, flush=True)
else:
    (out / 'ready-for-final-identity-review.json').write_text(json.dumps(dict(school=key, source_batch_complete=True, canonical_unchanged=True, all_admitted_facts_preserved=True, no_non_audit_gate_findings=True, overlay=str(overlay), native_producer_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], supplemental_identity_cases=board.get('supplemental_identity_cases', []), supplemental_review_required='The stock identity population omits positive identifier bindings and already-anchored finite additions. Independently review each new positive binding and newly eligible work in addition to the mandatory stock sample.'), ensure_ascii=False, indent=2) + '\n')
