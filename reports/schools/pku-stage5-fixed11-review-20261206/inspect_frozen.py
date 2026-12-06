import pathlib,json,sys,os,subprocess,hashlib,shutil
root=pathlib.Path('/n/fs/resemble/homogenizing-science/scratch/stage5-pku-fixed11-independent-20261206');src=pathlib.Path('/n/fs/resemble/homogenizing-science/scratch/first40-stage05-20261203/reviewed-draws-1206/batch/pku');wt=pathlib.Path('/n/fs/resemble/homogenizing-science/worktrees/ucsd-stage5-review-20261206')
for n in ['frozen-draw.json','frozen-cases.json','draw-receipt.json','review-page.md']:shutil.copy2(src/n,root/n)
if not (root/'overlay').exists():shutil.copytree(src/'overlay',root/'overlay',symlinks=True)
route=root/'overlay/school-data/pku/reviewed'
if route.is_symlink() and route.resolve()!=root/'overlay/hierarchy/pku/reviewed':
 route.unlink();route.symlink_to(root/'overlay/hierarchy/pku/reviewed',target_is_directory=True)
assert route.resolve()==root/'overlay/hierarchy/pku/reviewed'
# Make the reviewed audit parent demonstrably private, regardless of source overlay topology.
audit=root/'overlay/hierarchy/pku/reviewed/audit-identity.json';assert not audit.is_symlink();assert not audit.parent.is_symlink()
env=dict(os.environ,PYTHONPATH=str(wt/'tools'))
for key,part in [('CODE',''),('WORK',''),('HIERARCHY','hierarchy'),('SCHOOLS_TREE','school-data'),('CENSUS','census'),('LISTINGS','listings'),('PERIODS','periods'),('CAPTURES','captures')]:env['CS_ATLAS_'+key]=str(root/'overlay'/part)
(root/'overlay-environment.json').write_text(json.dumps({k:v for k,v in env.items() if k.startswith('CS_ATLAS_') or k=='PYTHONPATH'},indent=2)+'\n')
code="""import stage_audit as A,census_overrides as CO,stage_gate as SG,json;print(json.dumps({'population':A.population('pku','identity'),'effective':CO.section('pku'),'pis':SG.pis_of('pku')},ensure_ascii=False,default=str))"""
p=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,check=True);(root/'reproduced-current-inputs.json').write_text(p.stdout)
now=json.loads(p.stdout);prior=json.loads((wt/'reports/schools/pku-stage5-review-20261206/frozen-canonical-cases.json').read_text());signed=json.loads((wt/'reports/schools/pku-stage5-review-20261206/casewise-verdicts.json').read_text());cases=json.loads((src/'frozen-cases.json').read_text());draw=json.loads((src/'frozen-draw.json').read_text());proof={x['name']:x for x in signed['cases']};out=[]
for n in draw['sample']:
 x=now['population'][n];assert x==[cases[n]['fingerprint'],cases[n]['facts']];assert x[0]==draw['population'][n]
 a=dict(prior[n]['effective_override']);b=dict(now['effective'][n]);old=a.pop('source_owned_publication_review');new=b.pop('source_owned_publication_review');assert b.pop('no_identity',None) is False and not a.pop('no_identity',None),(n,'unexpected hold delta');assert a==b,(n,'other override changed');assert next(p for p in now['pis'] if p['name']==n)==prior[n]['current_pi'],(n,'PI changed')
 approved=set(proof[n]['verified_identity_source_hashes'])|set(proof[n]['work_sources']);unapproved=[e.get('sha256') for e in new['evidence'] if e.get('sha256') not in approved]
 out.append({'name':n,'fingerprint':x[0],'other_effective_override_exact_after_explicit_absent_to_false_no_identity':True,'current_pi_exact':True,'review_fields_before':list(old),'review_fields_now':list(new),'unapproved_new_evidence':unapproved,'rationale':proof[n]['rationale'],'credited_count':proof[n]['credited_entry_count'],'original_work_sources':proof[n]['work_sources']})
(root/'case-boundary-inspection.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
