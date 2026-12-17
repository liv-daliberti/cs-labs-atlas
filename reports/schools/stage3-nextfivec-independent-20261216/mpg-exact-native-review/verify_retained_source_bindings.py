"""Independent read-only verification of full MPG scientific delta and every edition date source."""
import pathlib,json,gzip,zlib,sqlite3,hashlib,collections,subprocess,re,copy,unicodedata
import atlas_paths as P
B=P.SCRATCH/'stage3-next-fivec-20261216';D=B/'root/mpg-guarded-native-v1';O=B/'independent/mpg-exact-native-science-and-code-review-v1';O.mkdir(exist_ok=True)
def h(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=h(p))
def load(p):
 p=pathlib.Path(p);raw=p.read_bytes();return json.loads(gzip.decompress(raw)if p.suffix=='.gz'else raw)
def rows(p):return [json.loads(x)for x in gzip.decompress(pathlib.Path(p).read_bytes()).splitlines()]
def diffs(a,b,path=''):
 if type(a)!=type(b):return [(path,a,b)]
 if isinstance(a,dict):
  out=[]
  for k in a.keys()|b.keys():
   if k not in a or k not in b:out.append((path+'/'+k,a.get(k,'<MISSING>'),b.get(k,'<MISSING>')))
   else:out.extend(diffs(a[k],b[k],path+'/'+k))
  return out
 if isinstance(a,list):
  if len(a)!=len(b):return [(path,a,b)]
  return [v for i,(x,y)in enumerate(zip(a,b))for v in diffs(x,y,path+'/'+str(i))]
 return []if a==b else[(path,a,b)]
p=load(D/'PLAN.json');out=p['approved_whole_outputs'];proof=load(p['all_553_actual_date_bindings']['path']);oldpis=load(P.data('pis.json','mpg'));newpis=load(out['pis.json']['path']);pd=diffs(oldpis,newpis);assert len(pd)==1 and pd[0][0].endswith('/periods/0/asof')and pd[0][1:]==('2026-12-07','2026-12-17'),pd
old=rows(P.data('lab_papers.jsonl.gz','mpg'));new=rows(out['lab_papers.jsonl.gz']['path']);assert len(old)==len(new)==5030
changes=[];change_keys={};pi_index=collections.Counter()
for i,(x,y)in enumerate(zip(old,new)):
 for path,a,b in diffs(x,y):
  assert re.fullmatch('/editions/[0-9]+/date',path)and a=='<MISSING>',(i,path,a,b)
  e=int(path.split('/')[2]);localindex=pi_index[y['pi']];change_keys[(y['pi'],i,e)]=b;changes.append(dict(global_paper_index=i,pi=y['pi'],pi_paper_index=localindex,edition_index=e,new_date=b))
 pi_index[y['pi']]+=1
assert len(changes)==553 and len({x['global_paper_index']for x in changes})==473
assert len(proof['proof'])==553 and not proof['unresolved']
con=sqlite3.connect(P.data('openalex-sweep.sqlite','mpg').resolve().as_uri()+'?mode=ro',uri=True);con.row_factory=sqlite3.Row
post=load(P.data('post-snapshot-works.json','mpg'))['works'];persons=load(P.data('dblp-dump-persons-school.json.gz','mpg'))['persons'];pis={r['pi']:r for r in oldpis};pages={};verified=[];title_mismatches=[]
def norm(x):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',x).casefold())
for x in proof['proof']:
 key=(x['pi'],x['paper_index'],x['edition_index']);assert change_keys.pop(key)==x['wanted_date'];assert x['complete_edition']['date']==x['wanted_date'];ok=[]
 for match in x['actual_source_matches']:
  source=match['complete_actual_source'];work=source['actual_raw_work'];md=source['source_metadata']
  if source['source_type']=='actual_school_sweep_page':
   k=(md['year'],md['page'])
   if k not in pages:
    r=con.execute('select * from pages where year=? and page=?',k).fetchone();assert r;raw=r['body']
    try:raw=zlib.decompress(raw)
    except zlib.error:pass
    assert hashlib.sha256(raw).hexdigest()==md['actual_page_decoded_sha256'];doc=json.loads(raw);pages[k]=dict(records={a['id']:a for a in (doc if isinstance(doc,list)else doc['results'])},fetched_at=r['fetched_at'],sha256=hashlib.sha256(raw).hexdigest())
   page=pages[k];assert page['fetched_at']==md['fetched_at'];assert page['records'][work['id']]==work
  else:
   assert source['source_type']=='existing_sha_valid_independently_reviewed_postsnapshot_work';entry=post[md['actual_reviewed_record_key']];assert entry==md['complete_reviewed_entry']and entry['record']==work
   assert entry['reviewed_by']and entry['reviewed_on']
  edition=x['complete_edition'];assert edition.get('oa')==work['id']
  if match['method']=='literal_actual_publication_date_or_year':assert x['wanted_date']in(work.get('publication_date'),str(work.get('publication_year')))
  else:
   assert match['method']=='R_PAP_26_38_actual_PI_DBLP_venue_year_for_deposit';q=match['qualification'];v=match['actual_DBLP_venue'];pid=v['actual_person_page'];r=v['complete_DBLP_venue_record'];assert r in persons[pid]['pubs'];assert pid in pis[x['pi']]['dblp']or pid in pis[x['pi']].get('dblpPids',[]),(x['pi'],pid,pis[x['pi']]['dblp'])
   assert q['dblp_key']==r['key']and q['venue_year']==r['year']and x['wanted_date']==str(r['year']);assert r['type']in('article','inproceedings','incollection','book');assert '/corr/'not in r['key']and '/iacr/'not in r['key']and '/eccc/'not in r['key']
   if norm(work.get('title',''))!=norm(r['title']):title_mismatches.append(dict(pi=x['pi'],oa=work.get('title'),dblp=r['title'],doi=work.get('doi'),key=r['key']))
  ok.append(dict(method=match['method'],source_type=source['source_type'],work_id=work['id'],source_metadata={k:v for k,v in md.items()if k!='complete_reviewed_entry'},actual_DBLP_venue=match.get('actual_DBLP_venue'),qualification=match.get('qualification')))
 verified.append(dict(pi=x['pi'],paper_index=x['paper_index'],edition_index=x['edition_index'],new_date=x['wanted_date'],verified_actual_sources=ok))
assert not change_keys
oldc=load(P.data('collection.json.gz','mpg'));newc=load(out['collection.json.gz']['path']);op={r['id']:r for r in oldc['people']};np={r['id']:r for r in newc['people']};removed=[op[k]for k in op.keys()-np.keys()];assert len(removed)==2 and {r['name']for r in removed}=={'Eva Bruggiser','Joanna Biega'};assert all(op[k]==np[k]for k in op.keys()&np.keys())and not np.keys()-op.keys()
assert {k:v for k,v in oldc.items()if k!='people'}=={k:v for k,v in newc.items()if k!='people'}
# Exact structural reference exclusion over every other collection field and all PI/student objects.
for r in removed:
 assert r['roles']==['faculty']and not r['contexts']and r['profileUrl']is None
 for obj in [{k:v for k,v in oldc.items()if k!='people'},oldpis,load(P.data('students.json','mpg'))]:assert r['id']not in json.dumps(obj)
assert load(P.data('home-departments-school.json','mpg'))==load(out['home-departments.json']['path']);assert load(P.data('students.json','mpg'))==load(out['students.json']['path'])
runtime=subprocess.check_output(['git','-C',str(P.ROOT/'code'),'diff','--name-only','607c1cf8316c11a35c902f6f511c298e1f74447c',p['runtime_commit'],'--','tools','schemas','vendor','paths.sh','schools/mpg.toml'],text=True);assert not runtime,runtime
result=dict(status='INDEPENDENT_MPG_WHOLE_SCIENTIFIC_DELTA_AND_EVERY_DATE_SOURCE_MECHANICALLY_VERIFIED_PENDING_CODE_AND_SEMANTIC_REVIEW',reviewer='codex-stage3-nextfivec-independent-20261216',plan=ref(D/'PLAN.json'),PI_diff=pd,paper_count=5030,changed_papers=473,date_fields=553,all_actual_page_bodies_rehashed=len(pages),literal_and_DBLP_date_source_bindings=verified,DBLP_title_differences_for_personal_scope_review=title_mismatches,collection_removed_complete=removed,all_other_collection_and_PI_student_home_objects_conserved=True,runtime607_to3db_exact=True,canonical_writes=0,source_writes=0,activation_approval=False)
(O/'ACTUAL-INDEPENDENT-WHOLE-SCIENCE-AND-553-SOURCE-BINDING-VERIFICATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('INDEPENDENT553',len(verified),'pages',len(pages),'title_differences',len(title_mismatches));print(json.dumps(title_mismatches,ensure_ascii=False))
