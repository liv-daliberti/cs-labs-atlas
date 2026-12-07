"""Freeze the actual completed PKU source batch; do not reuse audit verdicts."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O
import school_closeout as C

KEY = 'pku'
ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / os.environ.get('ATLAS_PKU_FINAL_DRAW_DIR', 'final-bounded-owned-audit')
OVERLAY = OUT / 'overlay'
SOURCE = Path(os.environ['CS_ATLAS_TOOLS']).parent
assert not OUT.exists(), 'One immutable source batch and fresh actual draw only'
specs = C.input_specs(KEY)
before = {p: C.fingerprint(p, s['content']) for p, s in specs.items()}
OUT.mkdir()
O.build(KEY, OVERLAY, worktree=Path(os.environ['SNAPSHOT_REPO']), private=True)
for folder in {O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()), P.data('census-overrides.json', root=OVERLAY).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
for source_dir, target_dir in [(P.school_part(KEY, 'reviewed', root=SOURCE, layout='split'), O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of())),
                               (P.data('census-overrides.json', root=SOURCE, layout='split').parent, P.data('census-overrides.json', root=OVERLAY).parent)]:
    for source in source_dir.rglob('*'):
        if source.is_file():
            target = target_dir / source.relative_to(source_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
manifest = json.loads((SOURCE / 'reports/schools/pku-stage5-20261206/final-bibliography-union.json').read_text())
bib = Path(manifest['output']['path'])
assert hashlib.sha256(bib.read_bytes()).hexdigest() == manifest['output']['sha256']
persons = json.loads(gzip.decompress(bib.read_bytes()))['persons']
bindings = json.loads((P.school_part(KEY, 'reviewed', root=SOURCE, layout='split') / 'identity-bindings-school.json').read_text())
assert all(pid in persons for row in bindings.values() for pid in row.get('dblp') or [])
shutil.copy2(bib, O.out_part(OVERLAY, KEY, 'raw', layout=O.layout_of()) / 'dblp-dump-persons-school.json.gz')
base = ROOT / 'protocol-refresh' / 'overlay'
shutil.copy2(O.out_part(base, KEY, 'derived', layout=O.layout_of()) / 'dblp-ids.json', O.out_part(OVERLAY, KEY, 'derived', layout=O.layout_of()) / 'dblp-ids.json')
recovery_review = P.school_part(KEY, 'reviewed', root=SOURCE, layout='split') / 'paper-recovery-review.json'
if recovery_review.exists():
    import paper_recoveries
    target = O.out_part(OVERLAY, KEY, 'work', layout=O.layout_of()) / 'dblp-recovered.jsonl.gz'
    old = [json.loads(line) for line in gzip.open(target, 'rt')] if target.exists() else []
    paper_recoveries.materialize(recovery_review, SOURCE, target)
    current = {(r['pi'], r['dblp_key']): r for r in map(json.loads, gzip.open(target, 'rt'))}
    assert all(current[(r['pi'], r['dblp_key'])] == r for r in old)
audit = O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()) / 'audit-identity.json'
if audit.exists():
    shutil.copy2(audit, OUT / 'historical-canonical-audit-not-current.json')
    audit.unlink()
env = dict(os.environ, CS_ATLAS_CODE=str(OVERLAY), CS_ATLAS_WORK=str(OVERLAY),
           CS_ATLAS_HIERARCHY=str(OVERLAY / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(OVERLAY / 'school-data'),
           CS_ATLAS_CENSUS=str(OVERLAY / 'census'), CS_ATLAS_LISTINGS=str(OVERLAY / 'listings'),
           CS_ATLAS_PERIODS=str(OVERLAY / 'periods'), CS_ATLAS_CAPTURES=str(OVERLAY / 'captures'),
           CS_ATLAS_SCHOOL_CONFIGS=str(SOURCE / 'schools'), PYTHONPATH=os.environ['CS_ATLAS_TOOLS'])
for tool in ('census_build.py', 'home_departments_school.py'):
    subprocess.run([sys.executable, '-u', str(Path(os.environ['CS_ATLAS_TOOLS']) / tool), KEY], env=env, check=True)
names_code = """import hashlib,json,sys;from pathlib import Path
from pihier.common import Ctx
from pihier import census,students,identity
root=Path(sys.argv[1]);out=Path(sys.argv[2]);ctx=Ctx('pku')
census.load(ctx);census.reviewed_inputs(ctx);census.pi_records(ctx);census.index_pis(ctx)
students.gather(ctx);identity.anchors(ctx)
current={(p['pi'],n) for p in ctx.pis for n in p.get('names') or []}
paths=[root/'admitted/pis.json',root/'final-bounded-owned-audit-successor/overlay/school-data/pku/derived/pis.json']
checks=[]
for path in paths:
    previous=json.loads(path.read_text());old={(p['pi'],n) for p in previous for n in p.get('names') or []}
    missing=sorted(old-current)
    checks.append(dict(previous=str(path),previous_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),previous_names=len(old),current_names=len(current),missing=missing,added=sorted(current-old),all_previous_forms_preserved=not missing))
receipt=dict(scope='Read-only stock census.load/reviewed_inputs/pi_records/index_pis, students.gather and identity.anchors; no sweep/paper stage or package writes. Complete exact name-pair comparisons against every original admitted and previous failed-native name form.',checks=checks,current_names=sorted(current),Fuqing_names=sorted(n for pi,n in current if pi=='杨芙清'))
(out/'pre-native-name-preservation.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\\n')
assert all(c['all_previous_forms_preserved'] for c in checks), checks
print('ALL_PRIOR_NAME_FORMS_PRESERVED',[(c['previous_names'],c['current_names']) for c in checks],flush=True)
"""
subprocess.run([sys.executable, '-u', '-c', names_code, str(ROOT), str(OUT)], env=env, check=True)
code = """import hashlib,json,sys;from pathlib import Path
import stage_audit as A,stage_gate as G,census_overrides as CO,atlas_paths as P
out=Path(sys.argv[1]);pop=A.population('pku','identity')
assert pop and all(f.get('owned_per_work_only') for _,f in pop.values()), 'Unexpected actual identity class; inspect before review'
draw=A.draw('pku','identity','codex-pku-stage5-20261206',redraw=True)
assert set(draw['sample'])==set(pop) and draw['reviewer'] is None and not draw['verdicts']
lists=json.loads(P.data('pi-publication-lists.json','pku').read_text());sec=CO.section('pku');pis={r['name']:r for r in G.pis_of('pku')}
cases=[dict(person=k,fingerprint=fp,stock_facts=facts,source_override=sec[k],credited_works=lists[k],census_person=pis[k])for k,(fp,facts)in sorted(pop.items())]
(out/'frozen-draw.json').write_text(json.dumps(draw,ensure_ascii=False,indent=2)+'\\n')
(out/'frozen-cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\\n')
(out/'review-page.md').write_text(A.review_page('pku','identity'))
print('ACTUAL_FINAL_OWNED_CLASS',len(pop),draw['seed'],draw['sample_hash'],draw['population'],flush=True)
"""
subprocess.run([sys.executable, '-u', '-c', code, str(OUT)], env=env, check=True)
draw = json.loads((OUT / 'frozen-draw.json').read_text())
old_path = SOURCE / 'reports/schools/pku-actual13-review-20261206/signed-audit-identity.json'
old = json.loads(old_path.read_text())
comparison = {k: dict(before=fp, current=draw['population'].get(k), unchanged=draw['population'].get(k) == fp) for k, fp in old['population'].items()}
changed = [p for p, s in specs.items() if C.fingerprint(p, s['content']) != before[p]]
receipt = dict(source_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], private_overlay=str(OVERLAY),
               draw_path=str(OUT / 'frozen-draw.json'), case_packet_path=str(OUT / 'frozen-cases.json'),
               seed=draw['seed'], sample_hash=draw['sample_hash'], population=draw['population'], actual_case_count=len(draw['population']),
               previous_signed_audit=str(old_path), previous_population_comparison=comparison, previous_audit_carried_forward=False,
               population_sha256=hashlib.sha256(json.dumps(draw['population'], sort_keys=True).encode()).hexdigest(),
               source_files={str(p.relative_to(OVERLAY)): hashlib.sha256(p.read_bytes()).hexdigest() for p in O.out_part(OVERLAY, KEY, 'reviewed', layout=O.layout_of()).rglob('*') if p.is_file()},
               code_review_versions={name: hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() for name in ['tools/stage_audit.py', 'tools/stage_gate.py', 'tools/census_overrides.py', 'tools/pihier/names.py']},
               canonical_inputs=before, canonical_unchanged=not changed, changed_canonical_inputs=changed,
               bibliography_union=manifest, reviewer=None, verdicts=[], status='Fresh actual draw; genuine independent review pending')
if os.environ.get('ATLAS_PKU_PRIOR_FROZEN_DRAW'):
    prior = ROOT / os.environ['ATLAS_PKU_PRIOR_FROZEN_DRAW']
    receipt['superseded_frozen_draw'] = dict(path=str(prior), sha256=hashlib.sha256(prior.read_bytes()).hexdigest(),
                                            preserved_unchanged=True, verdicts_carried_forward=False)
(OUT / 'draw-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
assert not changed, changed
print('FINAL_BOUNDED_CLASS_PACKET_READY', str(OUT), flush=True)
