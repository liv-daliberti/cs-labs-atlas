"""Freeze approved WHU source batch, admitted facts and actual class on one private overlay."""
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import overlay_root as O
import school_closeout as C

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
spec = importlib.util.spec_from_file_location('positive_facts', source / 'reports/schools/whu-four-private-native-20261207/positive_facts.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
key = 'whu'
root = P.SCRATCH / 'stage5-whu-native-20261207'
out = root / 'four-approved-current-class'
overlay = out / 'overlay'
assert not out.exists(), 'Immutable batch: retain prior attempts; use a separately versioned successor if needed.'
specs = C.input_specs(key)
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json', 'census-faculty.json'):
    specs[str(P.data(name, key))] = dict(content=True)
before = {p: C.fingerprint(p, s['content']) for p, s in specs.items()}
out.mkdir(parents=True)
admitted = out / 'admitted'
admitted.mkdir()
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
    shutil.copy2(P.data(name, key), admitted / name)
baseline = F.facts(admitted)
(out / 'admitted-positive-facts.json').write_text(json.dumps({k: sorted(v) for k, v in baseline.items()}, ensure_ascii=False, indent=2) + '\n')
approval = source / 'reports/schools/first40-stage05-20261203/whu-four-independent-finite-amendment-review.json'
assert hashlib.sha256(approval.read_bytes()).hexdigest() == '60772d9197ab16a495a6c3b93b4f4017efa185cff7b4031c3af65861adeac222'
proposal = source / 'reports/schools/whu-stage5-source-proposals-20261207/four-finite-primary-amendment-proposals.json'
assert hashlib.sha256(proposal.read_bytes()).hexdigest() == '08843933de55a2320f6ba885c5f810d273e70b814708bdea0b208f0b94330bb6'
# Clone current canonical inputs, then overlay only the three approved source files
# from the immutable job snapshot. Every executable child uses the pinned tools.
O.build(key, overlay, worktree=P.CODE, private=True)
for folder in {O.out_part(overlay, key, 'reviewed', layout=O.layout_of()), P.data('census-overrides.json', root=overlay).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
patches = {}
for name in ('census-overrides-school.json', 'identity-bindings-school.json', 'pi-publication-lists.json'):
    src = P.data(name, key, root=source, layout='split')
    dst = O.out_part(overlay, key, 'reviewed', layout=O.layout_of()) / name
    assert overlay.resolve() in dst.resolve().parents and not dst.is_symlink()
    shutil.copy2(src, dst)
    patches[name] = hashlib.sha256(src.read_bytes()).hexdigest()
audit = O.out_part(overlay, key, 'reviewed', layout=O.layout_of()) / 'audit-identity.json'
if audit.exists():
    shutil.copy2(audit, out / 'previous-canonical-audit-history-only.json')
    audit.unlink()
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
           CS_ATLAS_SCHOOL_CONFIGS=str(source / 'schools'), PYTHONPATH=os.environ['CS_ATLAS_TOOLS'])
preflight = """import atlas_paths as P,sys;from pathlib import Path
root=Path(sys.argv[1]).resolve()
assert all(root in P.data(n,'whu').resolve().parents for n in ['pis.json','students.json','lab_papers.jsonl.gz','report.json','identity-bindings-school.json','census-faculty.json'])
print('PRIVATE_WHU_ROUTES_VERIFIED',flush=True)
"""
subprocess.run([sys.executable, '-u', '-c', preflight, str(overlay)], env=env, check=True)
for tool in ('census_build.py', 'home_departments_school.py'):
    subprocess.run([sys.executable, '-u', str(source / 'tools' / tool), key], env=env, check=True)
stock = """import hashlib,json,sys;from pathlib import Path
from pihier.common import Ctx
from pihier import census,students,identity
import stage_audit as A,stage_gate as G,census_overrides as CO,atlas_paths as P
out=Path(sys.argv[1]);ctx=Ctx('whu')
census.load(ctx);census.reviewed_inputs(ctx);census.pi_records(ctx);census.index_pis(ctx);students.gather(ctx);identity.anchors(ctx)
current={(p['pi'],n)for p in ctx.pis for n in p.get('names')or[]}
old=json.loads((out/'admitted/pis.json').read_text());prior={(p['pi'],n)for p in old for n in p.get('names')or[]}
names=dict(previous_names=len(prior),current_names=len(current),missing=sorted(prior-current),added=sorted(current-prior),all_previous_forms_preserved=prior<=current,current_names_exact=sorted(current))
(out/'pre-native-name-preservation.json').write_text(json.dumps(names,ensure_ascii=False,indent=2)+'\\n');assert prior<=current,names
pop=A.population('whu','identity');assert pop and all(f.get('owned_per_work_only')for _,f in pop.values()),'Inspect actual unexpected identity class before any review'
draw=A.draw('whu','identity','codex-whu-stage5-source-20261207',redraw=True)
assert set(draw['sample'])==set(pop) and not draw['verdicts'] and draw['reviewer']is None
lists=json.loads(P.data('pi-publication-lists.json','whu').read_text());sec=CO.section('whu');people={x['name']:x for x in G.pis_of('whu')}
cases=[dict(person=n,fingerprint=fp,stock_facts=f,source_override=sec[n],credited_works=lists[n],census_person=people[n])for n,(fp,f)in sorted(pop.items())]
(out/'frozen-draw.json').write_text(json.dumps(draw,ensure_ascii=False,indent=2)+'\\n')
(out/'frozen-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\\n')
(out/'review-page.md').write_text(A.review_page('whu','identity'))
print('FRESH_ACTUAL_WHU_CLASS',len(pop),draw['seed'],draw['sample_hash'],flush=True)
"""
subprocess.run([sys.executable, '-u', '-c', stock, str(out)], env=env, check=True)
after = {p: C.fingerprint(p, s['content']) for p, s in specs.items()}
changed = [p for p in before if before[p] != after[p]]
assert not changed, changed
draw = json.loads((out / 'frozen-draw.json').read_text())
receipt = dict(source_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], school=key, private_overlay=str(overlay),
               independent_four_source_approval_sha256=hashlib.sha256(approval.read_bytes()).hexdigest(), approved_source_patches=patches,
               actual_case_count=len(draw['population']), population=draw['population'], seed=draw['seed'], sample_hash=draw['sample_hash'],
               frozen_draw_sha256=hashlib.sha256((out / 'frozen-draw.json').read_bytes()).hexdigest(),
               frozen_cases_sha256=hashlib.sha256((out / 'frozen-cases.json').read_bytes()).hexdigest(),
               source_files={str(p.relative_to(overlay)): hashlib.sha256(p.read_bytes()).hexdigest() for p in O.out_part(overlay, key, 'reviewed', layout=O.layout_of()).rglob('*') if p.is_file()},
               code_review_versions={name: hashlib.sha256((source / name).read_bytes()).hexdigest() for name in ['tools/stage_audit.py','tools/stage_gate.py','tools/census_overrides.py','tools/pihier/names.py']},
               admitted_file_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in admitted.iterdir()},
               admitted_positive_fact_counts={k: len(v) for k, v in baseline.items()},
               admitted_positive_facts_sha256=hashlib.sha256((out / 'admitted-positive-facts.json').read_bytes()).hexdigest(),
               canonical_inputs=before, canonical_unchanged=True, changed_canonical_inputs=[], reviewer=None, verdicts=[],
               status='Fresh actual current source class; independent review and stock record pending. No native/gate completion.',
               prepared_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(out / 'draw-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('WHU_CURRENT_CLASS_READY',str(out),flush=True)
