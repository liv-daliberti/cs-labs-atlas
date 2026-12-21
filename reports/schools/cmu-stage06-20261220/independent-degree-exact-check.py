import json,hashlib,sys,collections,copy,re
from pathlib import Path
from bs4 import BeautifulSoup
B=Path('/n/fs/resemble/homogenizing-science/scratch/cmu-stage06-20261220')
D=Path('/n/fs/resemble/homogenizing-science/worktrees/cmu-stage06-1220/reports/schools/cmu-stage06-20261220')
def load(p):return json.loads(Path(p).read_text())
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def filehash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=sys.argv[1] if len(sys.argv)>1 else 'v5'
p=B/f'proposed-degree-episode-repairs.combined.{v}.json'; q=B/f'degree-episode-replay.combined.{v}.json'
x=load(p);r=load(q); errors=[]; counts=collections.Counter()
def check(b,label):
 if not b:errors.append(label)
for binding in x['bindings']:check(filehash(binding['path'])==binding['sha256'],'binding '+binding['path'])
nativefile=next(b['path'] for b in x['bindings'] if b['sha256']==r['native_students_sha256'])
native={(pi,m['person']):m for pi,ms in load(nativefile).items() for m in ms}
guards={(c['pi'],c['person']):c for c in load(B/'student-repair-validation-guards.v2.json')['rows']}
f=load(D/'degree-episode-source-facts.v1.json');typed={(c['pi'],c['person'],c['sha256']):c for c in f['typed_pair_dispositions']}
plan={(c['pi'],c['person']):c for c in load(D/'independent-degree-pending373-dispositions.v1.json')['cases']}
expected_drop={k for k,c in plan.items() if c['disposition'].startswith('withdraw_')}
packets=[]
for b in x['bindings']:
 p0=Path(b['path'])
 if p0.parent==D and p0.name not in ['degree-episode-source-facts.v1.json','independent-degree-pending373-dispositions.v1.json']:
  packets.append((p0,load(p0)))
episodes=collections.defaultdict(list); protected=collections.defaultdict(list); covered=collections.defaultdict(set)
for packet,body in packets:
 for c in body['cases']:
  k=c['pi'],c['person'];check(c['before_native_sha256']==digest(native[k]),'fact-before '+str(k))
  episodes[k]+=c.get('source_episodes',[])
  for z in c.get('protected_reviewed_episodes',[]):protected[k].append(z['exact_existing_typed_episode'])
  refs=sum((list(c.get(t) or []) for t in ['source_judgments','RI_source_refs','source_refs','source_episodes','native_HCII_sources']),[])
  if c.get('original_sha256'):refs.append(c)
  covered[k]|={z.get('original_sha256') or z.get('sha256') for z in refs}
def expected_relation(e):
 role={'phd_alumnus':'phd','phd_student':'phd','masters_alumnus':'masters','masters_student':'masters'}.get(e['role'],e['role'])
 s=copy.deepcopy(e['source'])
 if s.get('kind','').startswith('independent_LTI') and s.get('quote_basis')=='literal_original_HTML_byte_excerpts_joined_by_editorial_ellipsis':
  lit=s['quote'];s['quote']=re.sub(r'\s+',' ',BeautifulSoup(lit,'html.parser').get_text(' ',strip=True)).strip();s['original_literal_html_quote']=lit;s['quote_basis']='Normalized visible text of the independently verified literal HTML excerpts. Original HTML, byte offsets and editorial excerpt separators remain attached; no labels are added.'
 result=dict(type='researched_advising' if 'advis' in e['relationship'] else 'researched_membership',role=role,years=e['years'],sources=[s]+copy.deepcopy(e.get('additional_sources') or []),years_basis=e['year_basis'],qualification=e.get('qualification') or '')
 if e.get('student_period_unproven'):result['student_period_unproven']=True
 if e.get('outside_2016_2026_window'):
  result.update(type='researched_membership',role='member',years=[],student_period_unproven=True);result['qualification']+=' Printed outside-window academic date is preserved in source proof, not an in-window student period.'
 return result
checks={(c['pi'],c['person']):c for c in r['correction_checks']}
check(len(checks)==len(x['cases']),'replay cardinality')
actualdrop=set();relationtypes=collections.Counter();unknown=[]
for c in x['cases']:
 k=c['pi'],c['person'];a=c['after_decision'];g=guards[k]
 check(c['before_native']==native[k] and digest(c['before_native'])==c['before_native_sha256'],'native-before '+str(k))
 guard=g['before_corrections'] or g.get('after_existing_hook_before_source_resolution')
 check(c['before_validation_member']==guard and a['expected_member_sha256']==digest(guard),'guard '+str(k))
 check(a['school']=='cmu' and a['pi']==k[0] and a['student']==k[1],'scope '+str(k))
 check(a['action'] in ['drop','replace_relations'],'action '+str(k))
 check(checks[k]['exact_postimage'],'replay '+str(k))
 if a['action']=='drop':
  actualdrop.add(k);check(k in expected_drop,'unauthorized drop '+str(k));counts['drops']+=1;continue
 rels=a['relations'];check(a['roles']==sorted({z['role'] for z in rels if z.get('role')}),'source-local roles '+str(k))
 expected={digest(expected_relation(e)) for e in episodes[k]}
 before_sources=[s for z in c['before_native']['relations'] for s in z.get('sources',[])]
 before_sha={s.get('sha256') for s in before_sources}
 accounted_sha={s.get('sha256') for z in rels for s in z.get('sources',[])}|{z['source'].get('sha256') for z in c['other_source_history']}
 check(before_sha<=accounted_sha,'lost source provenance '+str(k))
 for e in episodes[k]:
  if e['original_sha256'] in before_sha:
   er=expected_relation(e); stripped=[{k1:v1 for k1,v1 in z.items() if k1!='unverified_legacy_context'} for z in rels]
   check(er in stripped,'positive fact not materialized '+str((k,e['original_sha256'],e['year_basis'])))
 for z in protected[k]:check(z in rels,'protected episode changed '+str(k));counts['protected_checked']+=1
 for z in rels:
  relationtypes[z['type']]+=1
  zz=copy.deepcopy(z);zz.pop('unverified_legacy_context',None)
  if digest(zz) in expected:counts['independent_episode_relations']+=1;continue
  if z.get('years_basis')=='stated_academic_degree_date_point':
   for s in z['sources']:
    t=typed.get((*k,s['sha256']));check(t is not None and t['disposition']=='positive_named_author_adviser_academic_degree_point','degree source tie '+str(k))
    if t:
     check(z['years']==[t['actual_academic_year']] and [z['role']]==t['neutral_degree_levels'],'degree point level/date '+str(k));check(s.get('degree_date')==t['actual_academic_date'],'degree exactdate '+str(k))
     selected=[]
     for m in re.finditer(r'"name"\s*:\s*"Advisor\(s\)"\s*,\s*"value"\s*:\s*',s['quote']):
      selected.append(json.JSONDecoder().raw_decode(s['quote'][m.end():])[0])
     check(t['raw_adviser_field'] in selected,'degree literal adviser '+str(k))
   counts['typed_positive_points']+=1;continue
  if z in c['before_native']['relations']:counts['exact_old_relations']+=1;continue
  if z.get('student_period_unproven'):
   check(z['role']=='member' and z['years']==[] and z['type']=='researched_membership','hold eligibility '+str(k));check(bool(z.get('qualification')),'unqualified hold '+str(k));counts['generated_qualified_holds']+=1;continue
  # Existing quoted episode with sources split without changing role/years.
  matches=[old for old in c['before_native']['relations'] if all(old.get(fld)==z.get(fld) for fld in ['type','role','years']) and all(s in old.get('sources',[]) for s in z.get('sources',[]))]
  if matches:counts['source_split_unchanged_episode']+=1;continue
  unknown.append({'pi':k[0],'person':k[1],'name':c['name'],'type':z['type'],'role':z['role'],'years':z['years'],'basis':z.get('years_basis')})
 check(checks[k]['after']['name']==c['before_native']['name'] and checks[k]['after']['person']==c['before_native']['person'],'identity edited '+str(k))
check(actualdrop==expected_drop,'exact14drops')
if v not in ['v4','v5']:
 baseline=load(B/'proposed-degree-episode-repairs.combined.v5.json')
 check(x['bindings']==baseline['bindings'],'source bindings changed after V5')
 check(len(x['cases'])==len(baseline['cases']),'case scope changed after V5')
 nonaffirmative_bases={'unverified_legacy_attribution_context_only','unverified_legacy_attribution_and_author_spelling_context_only','unverified_legacy_attribution_with_site_search_name_context_only'}
 nonaffirmative_plans={'preserve_unverified_existing_attribution_with_explicit_name_variant_limit','preserve_unverified_prior_attribution_as_nondated_context','preserve_documented_quoted_adviser_history_as_undated_qualified_member'}
 for old,new in zip(baseline['cases'],x['cases']):
  check((old['pi'],old['person'])==(new['pi'],new['person']),'case order changed')
  old_dec=copy.deepcopy(old['after_decision']);new_dec=copy.deepcopy(new['after_decision'])
  old_dec.pop('evidence',None);new_dec.pop('evidence',None)
  for rel in new_dec.get('relations',[]):
   expected_flag=(rel.get('years_basis') in nonaffirmative_bases or rel.get('reviewed_verification_disposition') in nonaffirmative_plans or bool(rel.get('formal_source_scope_limits')) or rel.get('qualification','').startswith('Preserved prior attribution as explicitly unverified historical context only.'))
   actual_flag=rel.pop('unverified_legacy_context',None)
   check((actual_flag is True)==expected_flag,'explicit flag class '+str((new['pi'],new['person'])))
   if expected_flag:
    check(rel['type']=='researched_membership' and rel['role']=='member' and rel['years']==[] and rel.get('student_period_unproven') is True,'bad flag schema')
    counts['explicit_unverified_context_relations']+=1
  check(old_dec==new_dec,'SCI postimage changed beyond explicit context field '+str((new['pi'],new['person'])))
 check(counts['explicit_unverified_context_relations']==538,'538 expected flags')
check(r['proposal_sha256']==filehash(p),'replay proposal binding')
check(not x['pending'] and not r['pending_source_judgments'],'pending')
check(not r['unrelated_changes'],'unrelated changes')
check(len(r['preexisting_gather_only_pairs'])==391,'original391')
check(r['after_count']==5180 and r['before_count']==5194,'native projection counts')
check(r['original_gather_count']-r['proposed_gather_count']==14,'gather count delta')
check(not r['scientific_inputs_changed'] and not r['native_written'] and not r['network_used'],'replay no writes')
# LTI literal proof independently rehashed from recovered original files, not HTML semantics duplicated.
lti=load(D/'independent-LTI-current-whole-source-facts.v1.json');raws={}
for c in lti['cases']:
 for j in c['source_judgments']:
  receipt=j.get('raw_receipt') or {};rp=receipt.get('raw_path');sha=j['original_sha256']
  if rp and sha not in raws:
   raw=Path(rp).read_bytes();check(hashlib.sha256(raw).hexdigest()==sha,'LTI raw '+sha);raws[sha]=raw
 for e in c['source_episodes']:
  s=e['source'];raw=raws.get(s['sha256'])
  if raw is None:
   receipt=next((j.get('raw_receipt') for j in c['source_judgments'] if j['original_sha256']==s['sha256']),None)
   if receipt and receipt.get('raw_path'):raw=Path(receipt['raw_path']).read_bytes();check(hashlib.sha256(raw).hexdigest()==s['sha256'],'LTI episode raw');raws[s['sha256']]=raw
  for ex in s.get('quote_excerpts',[]):
   check(raw is not None and raw[ex['start_byte']:ex['end_byte']].decode(ex.get('encoding','utf-8'))==ex['text'],'LTI byteexcerpt '+str((c['pi'],c['person'])));counts['LTI_literal_excerpts']+=1
out=dict(proposal_sha256=filehash(p),preview_sha256=filehash(q),proposal_path=str(p),preview_path=str(q),counts=dict(counts),source_packets=len(packets),verified_LTI_raw_originals=len(raws),unclassified_relations=unknown,errors=errors,relation_types=dict(relationtypes),drop_keys=sorted(map(list,actualdrop)),no_scientific_writes=True,approval=False)
Path('/tmp/cmu-combined-independent-check.'+v+'.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({**out,'drop_keys':len(actualdrop),'unclassified_relations':unknown[:15],'errors':errors[:20]},ensure_ascii=False))
