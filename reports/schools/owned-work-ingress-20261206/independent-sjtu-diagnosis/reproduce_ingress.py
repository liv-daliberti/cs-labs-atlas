import os,pathlib,json,sqlite3,zlib,gzip,collections,hashlib,types,datetime,subprocess
import importlib.util
_bootstrap_spec=importlib.util.spec_from_file_location('school_web',pathlib.Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
_bootstrap=importlib.util.module_from_spec(_bootstrap_spec)
_bootstrap_spec.loader.exec_module(_bootstrap)
P=_bootstrap.P
import overlay_root as O
from pihier import identity as I,census as C
from pihier.common import norm_title,NOT_PAPERS
from pihier.periods import contains
s=P.SCRATCH/'stage5-sjtu-owned3-ingress-independent-20261206';facts=json.loads((s/'frozen-three-case-facts.json').read_text());seal=json.loads((s/'frozen-retained-native-seal.json').read_text());root=pathlib.Path(seal['overlay']);paths=lambda name,part:O.out_part(root,'sjtu',part,layout='school')/P.data(name,'sjtu').name
pis=json.load(open(paths('pis.json','derived')));ctx=types.SimpleNamespace(pis=pis);C.index_pis(ctx);ctx.n=collections.Counter();ctx.ov={pi:x['binding'] for pi,x in facts.items()};ctx.own_list=collections.defaultdict(dict)
for pi,x in facts.items():
 for w in x['credited_works']:ctx.own_list[pi][norm_title(w['title'])]=w.get('year')
for attr,factory in [('blocked',set),('reviewed_oa',set),('orcids',set),('verified',set),('dblp_doi',set),('dblp_title',dict),('lab_page',list),('advisee_names',list)]:setattr(ctx,attr,collections.defaultdict(factory))
targets=collections.defaultdict(list)
for pi,x in facts.items():
 for w in x['credited_works']:targets[norm_title(w['title'])].append((pi,w))
needles={'李柠':'tmlda','任明俊':'gaussianprocessbasedbayesian','郭为忠':'structuraldesignofanovelfamily'};needles2={'任明俊':'dataregistrationandfusionmethods'};matches=[];states={};counts={}
def inspect(w,source):
 title=w.get('title') or w.get('display_name') or '';key=norm_title(title);target=targets.get(key,[])
 if not target and not any(q in key for q in list(needles.values())+list(needles2.values())):return
 for pi,owned in target or [(n,None) for n,q in needles.items() if q in key]+[(n,None) for n,q in needles2.items() if q in key]:
  date=str(w.get('publication_date') or w.get('publication_year') or '');authors=[]
  for a in w.get('authorships') or []:
   raw=a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '';candidates=I.candidate_pis(ctx,raw);direct=I._authorship_identity(ctx,pi,w,a,None) if owned else None
   authors.append({'raw_name':raw,'author':a.get('author'),'raw_affiliation_strings':a.get('raw_affiliation_strings'),'institutions':a.get('institutions'),'target_in_candidate_pis':pi in candidates,'candidate_pis':candidates,'target_name_match':ctx.nm[pi].match(raw),'conditional_identity_if_called_after_name_gate':direct})
  periods=[{'start':p.get('start'),'end':p.get('end'),'asof':p.get('asof'),'actual_contains_result':contains(p.get('start'),p.get('end'),date,p.get('asof'))} for p in facts[pi]['pi'].get('periods',[])]
  matches.append({'pi':pi,'source':source,'raw_work':w,'credited_title':owned['title'] if owned else None,'exact_native_own_title_match':bool(owned),'authorship_ingress':authors,'publication_date_used':date,'native_period_tests':periods,'native_listing_years':[a.get('year') for a in facts[pi]['pi'].get('listings',[])],'raw_type_excluded_before_names':w.get('type') in NOT_PAPERS,'minimal_reproduction_only_no_admission':True})
for name,table in [('openalex-sweep.sqlite','pages'),('pi-works.sqlite','works')]:
 p=paths(name,'raw').resolve();st=p.stat();fp={'bytes':st.st_size,'modified_ns':st.st_mtime_ns};states[str(p)]=fp;seen=set();rows=0
 with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=0) as con:
  for row in con.execute('select body from '+table):
   value=json.loads(zlib.decompress(row[0]));works=value if isinstance(value,list) else [value]
   for w in works:
    rows+=1;seen.add(w.get('id'));inspect(w,name)
 assert fp=={'bytes':p.stat().st_size,'modified_ns':p.stat().st_mtime_ns};counts[name]={'records':rows,'unique_ids':len(seen)}
p=paths('dblp-recovered.jsonl.gz','work');before=hashlib.sha256(p.read_bytes()).hexdigest();recover=[]
with gzip.open(p,'rt') as f:
 for line in f:
  if not line.strip():continue
  w=json.loads(line);key=norm_title(w.get('title'))
  if key in targets:recover.append(w)
assert before==hashlib.sha256(p.read_bytes()).hexdigest()
# These are exact actual native methods on actual raw works; conditional identity is diagnostic only.
code={}
for path in ['tools/pihier/identity.py','tools/pihier/names.py','tools/pihier/common.py','tools/pihier/census.py']:
 old=subprocess.check_output(['git','show',seal['code_commit']+':'+path],cwd=P.CODE);current=(pathlib.Path(os.environ['CS_ATLAS_TOOLS']).parent/path).read_bytes();code[path]={'retained_sha256':hashlib.sha256(old).hexdigest(),'current_sha256':hashlib.sha256(current).hexdigest(),'byte_equal':old==current}
result={'reviewer':'codex-ucsd-review-20261206','job':os.environ['SLURM_JOB_ID'],'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'retained_code_commit':seal['code_commit'],'scan_code_commit':os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),'source_fingerprints_before_and_after_exact':states,'scan_counts':counts,'exact_four_owned_title_targets':{pi:[w['title'] for w in x['credited_works']] for pi,x in facts.items()},'matches':matches,'exact_recovery_matches':recover,'recovery_source_sha256':before,'code_comparison':code,'limits':'Read-only diagnostic only; conditional authorship identity would be reached only after name gate. An owned title alone does not choose which raw coauthor is the PI. No new alias, identity, appointment interval, source citation or native admission.'};(s/'actual-raw-and-ingress-reproduction.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('COMPLETE_RAW_SCAN',counts,'matches',len(matches),'recovered',len(recover),flush=True)
for n in facts:
 hits=[x for x in matches if x['pi']==n];print('CASE',n,'rawmatches',len(hits),'exact',sum(x['exact_native_own_title_match'] for x in hits),'target_name_candidates',sum(a['target_in_candidate_pis'] for x in hits for a in x['authorship_ingress']),'within_period',[(x['publication_date_used'],[p['actual_contains_result'] for p in x['native_period_tests']]) for x in hits],flush=True)
