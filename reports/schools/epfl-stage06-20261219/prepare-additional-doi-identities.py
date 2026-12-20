"""Freeze two newly verified same-DOI within-lab pairs; do not apply them."""
import collections
import copy
import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import atlas_paths as P
from pihier import students
from schema_check import validate

BASE=P.SCRATCH/'epfl-stage06-20261219';OUT=Path.cwd()/'reports/schools/epfl-stage06-20261219'
fp=OUT/'independent-residual-date-source-review.json';review=json.loads(fp.read_text())
probe_path=BASE/'all-member-preimages-after-identities.json';probe=json.loads(probe_path.read_text())
pre={(r['pi'],r['student']):r['pre_correction_member']for r in probe['members']}
inv=json.loads((BASE/'legacy-date-class-inventory.json').read_text())
pairs=[('Katerina Argyraki','Georgios Ioannidis','George Ioannidis','10.5075/epfl-thesis-8243'),
       ('Jean-Yves Le Boudec','Teklemariam Tsegay Tesfay','Tech Tsegay Tesfay','10.5075/epfl-thesis-7484')]
cases=[]
for pi,name_a,name_b,doi in pairs:
    a=next(m for(p,i),m in pre.items()if p==pi and m['name']==name_a)
    b=next(m for(p,i),m in pre.items()if p==pi and m['name']==name_b)
    residual=next(c for c in review['residual_cases']if c['pi']==pi and c['student']==a['person'])
    event=residual['institutional_event_metadata'];assert any(doi in u for u in event['doi_links'])
    owned=[f for f in inv['all_owned_facts']if f['pi']==pi and f['name']==name_b and doi in str(f.get('anchor_href'))]
    assert owned
    owned.sort(key=lambda f:f['source'].get('capture_sort',''),reverse=True);anchor=owned[0];s=anchor['source']
    evidence=[dict(url=event['source_url'],sha256=event['source_sha256'],quote=event['exact_entry_quote'])]
    for field in event['author_and_adviser_anchor_fields']:
        href=field.get('href')
        if href:evidence.append(dict(url=event['source_url'],sha256=event['source_sha256'],quote=href))
    for quote in [anchor['quote'],anchor['host_quote'],anchor['anchor_href']]:
        evidence.append(dict(url=s.get('capture_url')or s['url'],sha256=s['sha256'],quote=quote))
    d=dict(school='epfl',scope='within_lab',pi=pi,a=[a['person'],a['name']],b=[b['person'],b['name']],
        verdict='same_person',canonical_name=a['name'],
        reason='Exact same doctoral DOI binds the full institutional author name and the owned same-PI doctoral anchor under the alternate name. Preserve both existing source histories, roles and aliases; no global/cross-lab merge or missing-original recovery is asserted.',
        evidence=evidence,doctoral_doi=doi,source_facts_sha256=hashlib.sha256(fp.read_bytes()).hexdigest())
    cases.append(dict(case_id=f"{pi}|{a['person']}|{b['person']}",decision=d,pre_correction_a=copy.deepcopy(a),pre_correction_b=copy.deepcopy(b),
        source_chain=dict(institutional_event=event,owned_same_DOI_anchor=anchor,source_review_case_index=residual['case_index'])))
existing=json.loads(P.data('student-identity-review.json',root=Path.cwd()).read_text())
fixture=BASE/'additional-doi-identity-validation';path=P.data_w('student-identity-review.json',root=fixture);assert path.resolve().is_relative_to(fixture.resolve())
path.write_text(json.dumps(existing+[c['decision']for c in cases],ensure_ascii=False))
stu=collections.defaultdict(dict)
for(pi,pid),member in pre.items():stu[pi][pid]=copy.deepcopy(member)
before=copy.deepcopy(stu);assert students.identity_review(SimpleNamespace(here=fixture,school='epfl'),stu)==2
changed={c['decision']['pi']for c in cases};assert all(stu[pi]==members for pi,members in before.items()if pi not in changed)
assert sum(map(len,before.values()))-sum(map(len,stu.values()))==2
for c in cases:
    d=c['decision'];m=stu[d['pi']][d['a'][0]]
    assert set(m['roles'])==set(c['pre_correction_a'].get('roles')or[])|set(c['pre_correction_b'].get('roles')or[])
    assert len(m['relations'])==len(c['pre_correction_a']['relations'])+len(c['pre_correction_b']['relations'])
    c['predicted_merged_pre_correction_member']=m
errors=validate([c['decision']for c in cases],json.loads(Path('schemas/student-identity-review.schema.json').read_text()));assert not errors,errors[:3]
out=OUT/'proposed-additional-doi-identities.json'
out.write_text(json.dumps(dict(school='epfl',author='codex-epfl-stage06-20261219',status='frozen_pending_independent_exact_review',cases=cases,
    probe_sha256=hashlib.sha256(probe_path.read_bytes()).hexdigest(),source_review_sha256=hashlib.sha256(fp.read_bytes()).hexdigest(),
    validation=dict(schema_errors=0,exact_in_memory_merges=2,roles_and_relations_conserved=True,other_labs_unchanged=True)),indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(output=str(out),cases=len(cases),sha256=hashlib.sha256(out.read_bytes()).hexdigest())))
