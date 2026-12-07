"""Pinned-code read-only current WHU gate/population triage; no native build or decisions."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
spec=importlib.util.spec_from_file_location('school_web',Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
import stage_gate as gates
import stage_audit as audits
import census_overrides as overrides
r=web.P.SCRATCH/'stage5-whu-triage-independent-20261207';q=web.P.SCRATCH/'first40-stage05-20261203'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=['census-faculty.json','pis.json','pi-publication-lists.json','census-overrides-school.json','identity-bindings-school.json','dblp-ids.json','openalex-identity-review.json','audit-identity.json']
paths={n:web.P.data(n,'whu') for n in files}
def seals():return {n:dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size) if p.is_file() else None for n,p in paths.items()}
before=seals();g=gates.evaluate('whu',5);pis=gates.pis_of('whu');ov=overrides.section('whu');pop=audits.population('whu','identity');native=gates.read(paths['pis.json'],[]);native=native.get('pis',[]) if isinstance(native,dict) else native
missing={s.split(':')[0] for s in g['items'] if ': no DBLP id' in s};zero={s.split(':')[0] for s in g['items'] if ': anchors yield 0 papers' in s};wanted=missing|zero
rows=[]
for name in sorted(wanted):
 p=next(x for x in pis if x['name']==name);effective=ov.get(name,{});built=next((x for x in native if x.get('pi')==name),{})
 rows.append(dict(name=name,missing_anchor=name in missing,zero_yield=name in zero,declared_basis=gates.identity_basis(p,effective,gates.read(paths['pi-publication-lists.json'],{}).get(name)),census=p,effective_override=effective,native_summary={k:built.get(k) for k in ['pi','dblp','orcid','reviewedOpenAlex','counts','periods']},findings=[s for s in g['items'] if s.startswith(name+':')]))
after=seals();assert before==after
result=dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],gate=g,pi_count=len(pis),missing_anchor=len(missing),zero_yield=len(zero),distinct_people=len(wanted),overlap=len(missing&zero),owned_identity_audit_population=pop,remaining_cases=rows,current_inputs=before,stable_inputs=True,changed_inputs=[],scope='Read-only inventory/current stock gate only. No person/source/negative judgment, native or class approval.')
(r/'current-readonly-triage.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(gate=g['gate'],open=g['open'],pis=len(pis),missing=len(missing),zero=len(zero),distinct=len(wanted),identity_class=list(pop),stable_inputs=True),ensure_ascii=False))
