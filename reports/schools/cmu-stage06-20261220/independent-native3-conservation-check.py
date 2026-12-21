import os,json,gzip,collections,re,hashlib,importlib.util
from pathlib import Path
from types import SimpleNamespace
B=Path('/n/fs/resemble/homogenizing-science/scratch/cmu-stage06-20261220');ROOT=B/'candidate'
for key,sub in {'CS_ATLAS_CODE':'','CS_ATLAS_WORK':'','CS_ATLAS_HIERARCHY':'hierarchy','CS_ATLAS_CENSUS':'census','CS_ATLAS_PERIODS':'periods','CS_ATLAS_LISTINGS':'listings','CS_ATLAS_CAPTURES':'captures','CS_ATLAS_SCHOOLS_TREE':'school-data','CS_ATLAS_SCHOOL_CONFIGS':'schools'}.items():os.environ[key]=str(ROOT/sub)
os.environ['CS_ATLAS_DATA_LAYOUT']='school'
from pihier import identity as I
from pihier.names import Name,byline_name,toks,nosuffix
import atlas_paths as P
D=Path('/n/fs/resemble/homogenizing-science/worktrees/cmu-stage06-1220/reports/schools/cmu-stage06-20261220')
def load(p):return json.load(gzip.open(p,'rt')) if str(p).endswith('.gz') else json.load(open(p))
def rows(p):return [json.loads(z) for z in gzip.open(p,'rt')]
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def pk(z):return z['pi'],z['work'],z.get('oa')
a={pk(z):z for z in rows(B/'native-build1-before-final2/lab_papers.jsonl.gz')};b={pk(z):z for z in rows(ROOT/'school-data/cmu/derived/lab_papers.jsonl.gz')};oldpis={z['pi']:z for z in load(B/'native-build1-before-final2/pis.json')};pis={z['pi']:z for z in load(ROOT/'school-data/cmu/derived/pis.json')};oldmembers={pi:{z['person']:z for z in rr} for pi,rr in load(B/'native-build1-before-final2/students.json').items()};members={pi:{z['person']:z for z in rr} for pi,rr in load(ROOT/'school-data/cmu/derived/students.json').items()};C=load(ROOT/'school-data/cmu/derived/collection.json.gz');gepath=P.data('gap-evidence.json','cmu',root=ROOT);ge={z['pi']:z for z in load(gepath)} if gepath.exists() else {}
ctx=SimpleNamespace(school='cmu',here=ROOT,pis=list(pis.values()),stu=members,people=C['people'],ge=ge);claims=I.adviser_source_claims(ctx)
spec=importlib.util.spec_from_file_location('pihier.independent_native1_identity',B/'native2-code/tools/pihier/identity.py');oldI=importlib.util.module_from_spec(spec);spec.loader.exec_module(oldI);oldctx=SimpleNamespace(school='cmu',here=ROOT,pis=list(oldpis.values()),stu=oldmembers,people=C['people'],ge=ge);oldclaims=oldI.adviser_source_claims(oldctx)
advisers={pi:[(r,I.adviser_anchor_basis(pi,r,pis[pi]['names'],claims)) for r in rr.values()] for pi,rr in members.items()};advisers={pi:[(r,basis) for r,basis in rr if basis] for pi,rr in advisers.items()};oldadvisers={pi:[(r,oldI.adviser_anchor_basis(pi,r,oldpis[pi]['names'],oldclaims)) for r in rr.values()] for pi,rr in oldmembers.items()};oldadvisers={pi:[(r,basis) for r,basis in rr if basis] for pi,rr in oldadvisers.items()}
def witnesses(pi,paper,current=True):
 rr=advisers[pi] if current else oldadvisers[pi];raw=paper['authorship']['raw_name'];t=nosuffix(toks(byline_name(raw)));full=(len(t)>=2 and len(t[0])>1) or I.all_initials(pis[pi]['names'],raw)
 out=[]
 for row,basis in rr:
  forms=[row['name']]+list(row.get('aliases') or [])
  matching=[name for name in paper.get('byline',[]) if not Name(pis[pi]['names']).match(byline_name(name)) and I._advisee_coauthor([Name(forms)],[name],full)]
  if matching:out.append(dict(person=row['person'],name=row['name'],matched_byline_names=matching,advisory_basis=basis))
 return out
G5={(c['pi'],oa) for c in load(D/'proposed-two-identity-repairs.v1.json')['cases'] for rr in c['after_binding']['openalex_work_scope'].values() for oa in rr}
records=[]
for kind,keys in [('added',b.keys()-a.keys()),('removed',a.keys()-b.keys()),('changed',{k for k in a.keys()&b.keys() if a[k]!=b[k]})]:
 for k in sorted(keys,key=repr):
  old=a.get(k);new=b.get(k);row=new or old;pi=k[0];ident=row['identity'];aid=row['authorship'].get('author_id');currentw=witnesses(pi,row);oldw=witnesses(pi,row,False)
  schoolvia=row['authorship'].get('school_via',[]);named_via=[v.split(': ',1)[1] for v in schoolvia if v.startswith(('advisee on an unaffiliated byline: ','advisee at the school on the byline: '))]
  school_witnesses=[w for w in currentw if any(Name([w['name']]).match(byline_name(name)) for name in named_via)]
  identity_support=('exact_approved_G5_scope' if (pi,k[2]) in G5 else 'reviewed_author_id' if ident=='reviewed_openalex_author_id' and aid in pis[pi].get('reviewedOpenAlex',[]) else 'unchanged_existing_anchor_id' if aid and aid in oldpis[pi].get('oaAuthorIds',[]) else 'current_derived_anchor_id' if aid and aid in pis[pi].get('oaAuthorIds',[]) else 'literal_research_advisee_coauthor' if ident=='advisee_coauthor' and currentw else 'needs_review')
  lost=[dict(person=w['person'],name=w['name'],old_basis=w['advisory_basis'],new_basis=I.adviser_anchor_basis(pi,members[pi][w['person']],pis[pi]['names'],claims) if w['person'] in members[pi] else None,new_relation_scope=[dict(type=z['type'],role=z.get('role'),years=z.get('years'),student_period_unproven=z.get('student_period_unproven'),unverified_legacy_context=z.get('unverified_legacy_context'),qualification=z.get('qualification'),source_sha256=[s.get('sha256') for s in z.get('sources',[])]) for z in members[pi].get(w['person'],{}).get('relations',[])]) for w in oldw if not any(n['person']==w['person'] for n in currentw)]
  records.append(dict(kind=kind,pi=pi,work=k[1],oa=k[2],fields=sorted(f for f in (old or {}).keys()|(new or {}).keys() if (old or {}).get(f)!=(new or {}).get(f)) if kind=='changed' else None,before_sha256=digest(old) if old else None,after_sha256=digest(new) if new else None,identity=ident,author_id=aid,identity_support=identity_support,school_via=schoolvia,named_school_basis_witnesses=school_witnesses,current_research_advisee_witnesses=currentw,old_research_advisee_witnesses=oldw,lost_research_adviser_witnesses=lost))
result=dict(records=records,counts=dict(collections.Counter(z['kind'] for z in records)),claim_count=len(claims),old_claim_count=len(oldclaims),added_unresolved=[dict(pi=z['pi'],oa=z['oa'],identity_support=z['identity_support'],school_via=z['school_via']) for z in records if z['kind']=='added' and (z['identity_support']=='needs_review' or any(v.startswith('advisee ') for v in z['school_via']) and not z['named_school_basis_witnesses'])],removed_no_lost_advisers=[dict(pi=z['pi'],oa=z['oa'],old_identity=z['identity'],school_via=z['school_via'],current_witness_count=len(z['current_research_advisee_witnesses'])) for z in records if z['kind']=='removed' and not z['lost_research_adviser_witnesses']],scientific_native_or_store_writes=False)
Path('/tmp/cmu-native3-paper-policy-witnesses.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='records'},ensure_ascii=False))
from pihier import students as S,links as L
state=load(B/'final-native-run3/state.json');seal=load(B/'final-native-run3/inputs.json');manifest=load(B/'native-build1-before-final2/manifest.json');replay=load(B/'degree-episode-replay.combined.v6.json');proposed=load(B/'proposed-degree-episode-repairs.combined.v6.json');errors=[]
def fh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(value,issue,details=None):
 if not value:errors.append(dict(issue=issue,details=details))
check(state.get('ready_for_reviews') is True and state.get('slurm')==['33039249','COMPLETED','0:0'],'Exact producer not certified',state.get('slurm'))
for name in ['pis.json','students.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','report.json']:
 artifact=state['artifacts'][name];check(fh(artifact['path'])==artifact['sha256'],'Certified artifact changed',name)
for name,receipt in manifest.items():check(fh(B/'native-build1-before-final2'/name)==receipt['sha256'],'Native1 backup changed',name)
old2=load(B/'final-native-run2/state.json')['artifacts'];preserved2=load(B/'final-native-run3/native-before/products.json')
for name,receipt in preserved2.items():check(fh(receipt['path'])==receipt['sha256']==old2[name]['sha256'],'Failed Native2 not exactly preserved',name)
oldpop={(pi,r['person']):r for pi,rr in oldmembers.items() for r in rr.values()};pop={(pi,r['person']):r for pi,rr in members.items() for r in rr.values()};targets={(c['pi'],c['person']):c for c in replay['correction_checks']};drop={k for k,c in targets.items() if c['action']=='drop'};expected={k:c['after'] for k,c in targets.items() if c['action']!='drop'}
check(len(oldpop)==5194 and len(pop)==5180 and set(pop)==set(oldpop)-drop and len(drop)==14,'Student key conservation')
check(all(pop.get(k)==v for k,v in expected.items()),'Retained target postimages changed')
check(all(pop.get(k)==v for k,v in oldpop.items() if k not in targets),'Nontarget records changed')
sp=rows(ROOT/'school-data/cmu/derived/student_papers.jsonl.gz');spcount=collections.Counter((r['pi'],r['student']) for r in sp);contexts={k for k,c in expected.items() if c['relations'] and all(S.unverified_legacy_context(r) for r in c['relations'])}
check(len(contexts)==537 and all(k in pop and not spcount[k] and not L.student_link_role_eligible(pop[k]) and not L.student_relation_years(pop[k]) for k in contexts),'Unverified context retention/link boundary')
check(all((r['pi'],r['student']) in pop for r in sp),'Student-paper link references missing member')
raw391={(c['pi'],c['person']) for c in replay['preexisting_gather_only_pairs']};check(len(raw391)==391 and not raw391&set(pop),'Raw-only weak candidate resurrected')
programme8={ (r['pi'],r['person']) for r in replay['derived_programme_annotations'] if targets[(r['pi'],r['person'])]['after_student_eligible']};check(len(programme8)==8 and all(k in pop and spcount[k]>0 for k in programme8),'Affirmative programme existing weak/link policy')
core_fields=['pi','personIds','names','rank','title','departments','periods','mergedCensusRows'];check(set(pis)==set(oldpis) and len(pis)==470 and all(all(pis[pi].get(k)==oldpis[pi].get(k) for k in core_fields) for pi in pis),'PI core identities/ranks/periods changed')
g5cases={c['pi']:c for c in load(D/'proposed-two-identity-repairs.v1.json')['cases']};pi_deltas=[]
for pi,pirec in pis.items():
 fields=[k for k in oldpis[pi].keys()|pirec.keys() if oldpis[pi].get(k)!=pirec.get(k)];pi_deltas.append(dict(pi=pi,fields=sorted(fields))) if fields else None
 for key in fields:
  if key in ['counts','funnel','oaAuthorIds','openalexIds']:continue
  check(pi in g5cases and key=='reviewedOpenAlex' and pirec[key]==g5cases[pi]['after_binding']['openalex'],'PI nonderived/scientific identity field changed',dict(pi=pi,field=key))
 check(pirec['openalexIds']==list(dict.fromkeys(v.rstrip('/').split('/')[-1] for v in pirec.get('reviewedOpenAlex',[])+pirec.get('oaAuthorIds',[]) if v)),'Derived OpenAlex export not canonical',pi)
check(fh(ROOT/'school-data/cmu/derived/home-departments.json')=='3307598cfbd8c5a87b6931c6856b153782d73ea5cc07c7e07865bfb16dcbe989','Exact approved487homes changed')
policy_counts=collections.Counter();policy_findings=[]
for record in records:
 k=(record['pi'],record['work'],record['oa']);pi=k[0];old=a.get(k);new=b.get(k);category=None
 if record['kind']=='added':
  check(record['identity_support']!='needs_review','Added paper lacks established identity proof',list(k))
  check(not I.author_id_name_conflict(pis[pi]['names'],new['authorship']['raw_name']),'Added paper contradictory full PI name',list(k))
  named=[z for z in record['school_via'] if z.startswith('advisee ')]
  check(not named or bool(record['named_school_basis_witnesses']),'Added school basis lacks verified research-adviser source',list(k))
  if new['identity']=='advisee_coauthor':check(bool(record['current_research_advisee_witnesses']),'Added paper coauthor identity lacks literal adviser',list(k))
  category='approved_exact_G5_work' if (pi,k[2]) in G5 else 'existing_identity_with_verified_adviser_or_unchanged_affiliation_policy'
 elif record['kind']=='removed':
  folded=[(pk(row),edition) for row in b.values() if row['pi']==pi for edition in row.get('editions',[]) if edition.get('oa')==k[2] and edition.get('work')==k[1]]
  if folded:
   check(len(folded)==1,'Removed primary folded ambiguously',list(k));category='same_work_retained_as_edition'
  elif record['lost_research_adviser_witnesses']:
   check(not record['current_research_advisee_witnesses'],'Removed paper still has an eligible current research adviser witness',list(k));check(all(w['new_basis'] is None for w in record['lost_research_adviser_witnesses']),'Lost adviser still eligible',list(k));category='unsupported_prior_adviser_dependent_claim_withheld'
  else:
   aid=record['author_id'];seed=[r for r in records if r['kind']=='removed' and r['pi']==pi and r['author_id']==aid and r['lost_research_adviser_witnesses']]
   check(record['identity']=='advisee_anchored_author_id' and aid not in pis[pi]['oaAuthorIds'] and len(seed)>=2,'Removed derived identity lacks source-seed explanation',list(k));category='derived_author_anchor_loses_two_or_more_unsupported_adviser_seeds'
 elif record['fields']==['identity']:
  check(record['identity_support']!='needs_review','Changed identity label lacks current established author proof',list(k))
  if new['identity']=='advisee_coauthor':check(bool(record['current_research_advisee_witnesses']),'Changed coauthor identity lacks source proof',list(k))
  category='identity_reason_only_same_scientific_paper'
 elif record['fields']==['authorship']:
  oldauthor={k:v for k,v in old['authorship'].items() if k!='school_via'};newauthor={k:v for k,v in new['authorship'].items() if k!='school_via'}
  check(oldauthor==newauthor and bool(record['named_school_basis_witnesses']),'Authorship delta beyond valid adviser-witness substitution',list(k));category='same_authorship_with_verified_adviser_witness_substitution'
 elif record['fields']==['editions']:
  olded=old.get('editions',[]);newed=new.get('editions',[]);added=[e for e in newed if e not in olded]
  check(all(e in newed for e in olded) and bool(added) and all(e.get('work')==new['work'] for e in added),'Edition delta not append-only same-work aliases',list(k));category='additional_same_collection_work_edition_alias'
 else:check(False,'Unexplained paper delta',record)
 policy_counts[category]+=1;policy_findings.append(dict(pi=pi,work=k[1],oa=k[2],kind=record['kind'],category=category))
check(len(records)==98 and dict(result['counts'])=={'added':33,'removed':25,'changed':40},'Paper delta census changed')
check(all(state['gates'][str(k)].get('gate')=='pass' and not state['gates'][str(k)].get('open') for k in range(6)),'Native prerequisite gates0–5 not all clear')
final=dict(schema_version=1,school='cmu',reviewer='codex-cmu-homes-review-20261220',decision='accept_actual_native3_conservation_and_existing_policy_effects' if not errors else 'native3_conservation_findings_open',accepted=not errors,producer_job='33039249',producer_code_commit=seal['code_commit'],producer_certified=state.get('slurm'),actual_artifact_bindings=state['artifacts'],SCI_proposal_sha256=fh(B/'proposed-degree-episode-repairs.combined.v6.json'),SCI_preview_sha256=fh(B/'degree-episode-replay.combined.v6.json'),students=dict(before=5194,after=5180,explicit_drops=14,exact_retained_targets=2887,exact_unchanged_nontargets=2293,nonaffirmative_context_records=537,nonaffirmative_context_SP=0,previous_raw_weak_candidates_resurrected=0,affirmative_programme_cases_with_required_SP=len(programme8)),PIcore=dict(before=470,after=470,identities_ranks_periods_unchanged=True,metadata_deltas=pi_deltas),homes=dict(population=487,sha256=fh(ROOT/'school-data/cmu/derived/home-departments.json'),unchanged=True),papers=dict(before=len(a),after=len(b),deltas=result['counts'],policy_counts=dict(policy_counts),policy_findings=policy_findings,witness_packet=result),failed_Native2_preserved_products=preserved2,issues=errors,scientific_native_or_store_writes=False,qualification='This verifies actual conservation and the changed records under existing source-bound advisory identity, affiliation and edition rules. It does not claim all paper authorships independently source-audited, or replace final fixed student precision/recall audits, paper accuracy gates8/9 or canonical integration. No new source, alias, author cluster or SCI decision is authorized here.')
Path('/tmp/cmu-native3-conservation-final.json').write_text(json.dumps(final,indent=2,ensure_ascii=False)+'\n');print(json.dumps(dict(accepted=final['accepted'],issues=errors,student_summary=final['students'],paper_policy_counts=dict(policy_counts),paper_counts=[len(a),len(b)]),ensure_ascii=False))
