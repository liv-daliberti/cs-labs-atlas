"""Pinned stock population reproduction and independent recording on reviewer-only overlay."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
import stage_audit as audit
r=Path(os.environ['PKU_REVIEW_SCRATCH']);read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
draw=read(r/'frozen-draw.json');cases={c['person']:c for c in read(r/'frozen-cases.json')};receipt=read(r/'draw-receipt.json')
route=web.P.data('audit-identity.json','pku').resolve();expected=r/'overlay/hierarchy/pku/reviewed/audit-identity.json'
assert route==expected.resolve() and str(route).startswith(str(r.resolve())+'/')
assert not route.is_symlink() and not route.parent.is_symlink()
for name,h in receipt['code_review_versions'].items():assert sha(Path(os.environ['CS_ATLAS_TOOLS']).parent/name)==h,(name,'code boundary changed')
for name,h in receipt['source_files'].items():assert sha(r/'overlay'/name)==h,(name,'source boundary changed')
pop=audit.population('pku','identity');assert set(pop)==set(cases)==set(draw['population'])
for name,(fingerprint,facts) in pop.items():
 assert [fingerprint,facts]==[cases[name]['fingerprint'],cases[name]['stock_facts']]
 assert fingerprint==draw['population'][name]
assert len(pop)==len(draw['sample'])==19 and draw['worker']=='codex-pku-stage5-20261206'
assert audit.drawn_sample('pku','identity',draw['population'],50,draw['seed'])==draw['sample']
assert audit.sample_hash(draw['sample'],draw['population'])==draw['sample_hash']
result=dict(population=pop,audit_route=str(route),sample=draw['sample'],seed=draw['seed'],sample_hash=draw['sample_hash'],worker=draw['worker'],source_commit=receipt['source_commit'],draw_sha256=sha(r/'frozen-draw.json'),cases_sha256=sha(r/'frozen-cases.json'))
(r/'reproduced-actual-population.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
if '--record' in sys.argv:
 rows=read(r/'manual-verdicts.json');assert len(rows)==19 and {x['name'] for x in rows}==set(draw['sample'])
 for row in rows:assert row['verdict']=='pass' and row['fixed'] is False and row['fingerprint']==draw['population'][row['name']]
 route.write_text(json.dumps(draw,ensure_ascii=False,indent=2)+'\n')
 audit.record('pku','identity','codex-ucsd-review-20261206',rows)
 signed=read(route);assert len(signed['verdicts'])==19 and signed['reviewer']=='codex-ucsd-review-20261206'
 items,counts=audit.findings('pku','identity');assert not items,(items,counts)
 signed.update(verified_current_frame_equivalence_sha256=sha(r/'verified-current-frame-equivalence.json'),prior_scientific_casewise_sha256=read(r/'casewise-verdicts.json')['prior_scientific_casewise_sha256'],prior_signed_audit_sha256=read(r/'casewise-verdicts.json')['prior_signed_audit_sha256'],source_commit=receipt['source_commit'],source_draw_sha256=result['draw_sha256'],source_cases_sha256=result['cases_sha256'],independent_casewise_verdict_sha256=sha(r/'casewise-verdicts.json'),current104_quote_read_index_sha256=sha(r/'current104-quote-read-index.json'),scientific_source_authored_by_reviewer=False,independence_scope='Current corrected19 frame independently reproduced and newly signed. Complete19 case/facts packet byte-identical to prior actual19 primary review; all104 credited quote entries unchanged and original quote contexts freshly revalidated, all60 original bodies freshly rehashed. Scientific judgments explicitly reused only through verified source equivalence and bound prior casewise provenance; old d86 signature archived, not rebound. Exact current source/draw/cases/quote index and field-only normalization equivalence bound. All historical and qualified ownership/date/byline/genre/edition limits retained. No global IDs, periods, students, native or school approval.')
 route.write_text(json.dumps(signed,ensure_ascii=False,indent=2)+'\n');(r/'signed-audit-identity.json').write_bytes(route.read_bytes());(r/'stock-findings-after-record.json').write_text(json.dumps(dict(items=items,counts=counts),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(population=len(pop),seed=draw['seed'],sample_hash=draw['sample_hash'],reproduced=True,recorded='--record' in sys.argv,private_audit=str(route))))
