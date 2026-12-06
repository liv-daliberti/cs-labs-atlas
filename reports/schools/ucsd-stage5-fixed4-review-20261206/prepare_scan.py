import os,sys,json,pathlib,hashlib,shutil,subprocess,sqlite3,zlib,unicodedata,re,gzip,datetime
import importlib.util
_tool_spec = importlib.util.spec_from_file_location('school_web', pathlib.Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
_tool_bootstrap = importlib.util.module_from_spec(_tool_spec)
_tool_spec.loader.exec_module(_tool_bootstrap)
import atlas_paths as P
s=P.SCRATCH/'stage5-ucsd-fixed4-independent-20261206';src=P.SCRATCH/'first40-stage05-20261203/reviewed-draws-1206/batch/ucsd';wt=P.ROOT/'worktrees/ucsd-stage5-review-20261206';commit='9bf62603eb7c8ce17cdb1dc0b94d1873d30131c9'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
guard={str(P.data(n,'ucsd')):sha(P.data(n,'ucsd')) for n in ['audit-identity.json','identity-bindings-school.json','pi-publication-lists.json','group-source-evidence.json']}
for n in ['frozen-draw.json','frozen-cases.json','draw-receipt.json','review-page.md']:shutil.copy2(src/n,s/n)
if not (s/'overlay').exists():shutil.copytree(src/'overlay',s/'overlay',symlinks=True)
route=s/'overlay/school-data/ucsd/reviewed'
if route.is_symlink() and route.resolve()!=s/'overlay/hierarchy/ucsd/reviewed':
 route.unlink();route.symlink_to(s/'overlay/hierarchy/ucsd/reviewed',target_is_directory=True)
assert route.resolve()==s/'overlay/hierarchy/ucsd/reviewed'
folder=s/'overlay/hierarchy/ucsd/reviewed';assert not folder.is_symlink();manifest={}
for n in ['identity-bindings-school.json','group-source-evidence.json','pi-publication-lists.json','audit-identity.json']:
 b=subprocess.check_output(['git','show',commit+':hierarchy/ucsd/reviewed/'+n],cwd=wt);h=hashlib.sha256(b).hexdigest();path=folder/n;assert not path.is_symlink()
 if n in ['identity-bindings-school.json','audit-identity.json']:
  if n=='audit-identity.json':shutil.copy2(path,s/'copied-preparation-audit.json')
  path.write_bytes(b)
 else:assert sha(path)==h,(n,sha(path),h)
 manifest[n]={'source_commit':commit,'private_path':str(path),'sha256':h}
assert manifest['identity-bindings-school.json']['sha256']=='b27ba9559f5b09dae272009398d5497a6ac8bcd9c375276ae3bdeadab6f90090'
env=dict(os.environ,PYTHONPATH=str(wt/'tools'))
for key,part in [('CODE',''),('WORK',''),('HIERARCHY','hierarchy'),('SCHOOLS_TREE','school-data'),('CENSUS','census'),('LISTINGS','listings'),('PERIODS','periods'),('CAPTURES','captures')]:env['CS_ATLAS_'+key]=str(s/'overlay'/part)
(s/'overlay-environment.json').write_text(json.dumps({k:v for k,v in env.items() if k.startswith('CS_ATLAS_') or k=='PYTHONPATH'},indent=2)+'\n');(s/'current-source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
code="import stage_audit as A,census_overrides as CO,stage_gate as SG,json;print(json.dumps({'population':A.population('ucsd','identity'),'effective':CO.section('ucsd'),'pis':SG.pis_of('ucsd')},ensure_ascii=False,default=str))"
p=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,check=True);(s/'current-population-and-inputs.json').write_text(p.stdout);now=json.loads(p.stdout);frozen=json.loads((s/'frozen-cases.json').read_text());assert set(now['population'])==set(frozen)
for n,x in frozen.items():assert now['population'][n]==[x['fingerprint'],x['facts']],n
sweep=P.data('openalex-sweep.sqlite','ucsd');st=sweep.stat();fp={'bytes':st.st_size,'modified_ns':st.st_mtime_ns};assert fp=={'bytes':318455808,'modified_ns':1795550962526612000}
seen=set();hits=[];author_count=0
with sqlite3.connect(sweep.resolve().as_uri()+'?mode=ro',uri=True) as con:
 for year,page,blob in con.execute('select year,page,body from pages order by year,page'):
  for w in json.loads(zlib.decompress(blob)):
   wid=w.get('id')
   if wid in seen:continue
   seen.add(wid);matches=[]
   for a in w.get('authorships',[]):
    author_count+=1
    for value in [a.get('raw_author_name') or '',(a.get('author') or {}).get('display_name') or '']:
     words=re.findall('[a-z]+',''.join(c for c in unicodedata.normalize('NFKD',value.lower()) if not unicodedata.combining(c)))
     if 'jensen' in words and any(t.startswith('carlos') or t=='c' for t in words):matches.append(a);break
   if matches:hits.append({'id':wid,'doi':w.get('doi'),'title':w.get('title'),'publication_year':w.get('publication_year'),'publication_date':w.get('publication_date'),'authors':matches,'source_page':{'year':year,'page':page}})
assert fp=={'bytes':sweep.stat().st_size,'modified_ns':sweep.stat().st_mtime_ns}
(s/'independent-carlos-complete-sweep.json').write_text(json.dumps({'reviewer':'codex-ucsd-review-20261206','job':os.environ['SLURM_JOB_ID'],'source':str(sweep),'source_fingerprint':fp,'unique_works_scanned':len(seen),'authorships_scanned':author_count,'query':'Both raw/display NFKD names; exact Jensen token plus Carlos prefix or any C token, intentionally broad initials query only. No identifier binding.','matches':hits,'source_unchanged':True},ensure_ascii=False,indent=2)+'\n')
unchanged=guard=={p:sha(pathlib.Path(p)) for p in guard};assert unchanged
(s/'preparation-receipt.json').write_text(json.dumps({'source_commit':commit,'source_files':manifest,'actual_four_case_facts_and_fingerprints_unchanged':True,'canonical_reviewed_unchanged':unchanged,'canonical_before':guard,'job':os.environ['SLURM_JOB_ID'],'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n');print('PREP_AND_SCAN_COMPLETE',len(seen),author_count,len(hits),flush=True)
