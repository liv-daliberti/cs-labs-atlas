"""Measure eleven private WHU identity repairs; the current identity and home audits remain pending."""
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

spec = importlib.util.spec_from_file_location('positive_facts', source / 'reports/schools/whu-four-private-native-20261207/positive_facts.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
key = 'whu'
out = P.SCRATCH / 'whu-stage5-close-20261208' / ('eleven-native-probe-' + os.environ['SLURM_JOB_ID'])
assert not out.exists(), 'Retain each run; a restart requires an explicitly versioned output.'
out.mkdir(parents=True)
overlay = out / 'overlay'
review = source / 'reports/schools/whu-four-review-20261208'
audit = json.loads((review / 'signed-audit.json').read_text())
assert audit['reviewer'] == 'codex-stage5-20261208'
assert audit['worker'] != audit['reviewer']
assert len(audit['population']) == 4
assert all(v['verdict'] == 'pass' for v in audit['verdicts'])
specs = C.input_specs(key)
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json', 'census-faculty.json'):
    specs[str(P.data(name, key))] = dict(content=True)

def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}

before = state()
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
allowed = {'刘峰', '应时', '陈珉', '田天', '伍春香', '喻丹丹', '安杨', '康卓', '李春葆', '贺莲', '高建华'}
for name in ('census-overrides-school.json', 'identity-bindings-school.json', 'pi-publication-lists.json'):
    src = P.data(name, key, root=source, layout='split')
    current = json.loads(P.data(name, key).read_text())
    candidate = json.loads(src.read_text())
    changed = sorted(n for n in set(current) | set(candidate) if current.get(n) != candidate.get(n))
    assert set(changed) <= allowed, (name, changed)
    dst = O.out_part(overlay, key, 'reviewed', layout=O.layout_of()) / name
    assert overlay.resolve() in dst.resolve().parents and not dst.is_symlink()
    shutil.copy2(src, dst)
    patches[name] = dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(), changed_people=changed)
dst = O.out_part(overlay, key, 'reviewed', layout=O.layout_of()) / 'audit-identity.json'
shutil.copy2(review / 'signed-audit.json', dst)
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


child("from pathlib import Path;import atlas_paths as P,sys;r=Path(sys.argv[1]).resolve();assert all(r in P.data(n,'whu').resolve().parents for n in ('pis.json','students.json','lab_papers.jsonl.gz','census-faculty.json','audit-identity.json'));print('PRIVATE_WHU_ROUTES_VERIFIED')", overlay)
for tool in ('census_build.py', 'home_departments_school.py'):
    child("import runpy,sys;sys.argv=[sys.argv[1],'whu'];runpy.run_path(sys.argv[0],run_name='__main__')", source / 'tools' / tool)
child("import stage_audit as A;items,counts=A.findings('whu','identity');print('PENDING_CURRENT_IDENTITY_AUDIT',items,counts)")
seal = dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before,
            private_patches_pending_current_independent_audit=patches, overlay=str(overlay), signed_audit_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),
            baseline_fact_counts={k: len(v) for k, v in baseline.items()}, started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(out / 'input-seal.json').write_text(json.dumps(seal, ensure_ascii=False, indent=2) + '\n')
child("import runpy,sys;sys.argv=[sys.argv[1],'whu'];runpy.run_path(sys.argv[0],run_name='__main__')", source / 'tools/pi_hierarchy.py')
child("import json,sys;from pathlib import Path;import stage_gate as G;g={str(i):G.evaluate('whu',str(i))for i in range(6)};Path(sys.argv[1]).write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');print('GATES',{i:(v['gate'],len(v.get('unwaived_items',v.get('items',[]))))for i,v in g.items()})", out / 'gates.json')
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
               finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), canonical_promotion=False, acceptance_status='DIAGNOSTIC_ONLY: current homes and identity independent reviews pending')
(out / 'output-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
assert not changed, changed
assert not missing, 'Preservation findings require individual review before any promotion'
print('WHU_ELEVEN_DIAGNOSTIC_NATIVE_FINISHED', out, flush=True)
