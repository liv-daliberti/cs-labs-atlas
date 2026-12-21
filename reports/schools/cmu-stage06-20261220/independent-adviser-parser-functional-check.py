"""Independent whole-class functional check; reads only approved source metadata."""
import copy,hashlib,importlib.util,json,re,sys,collections
from pathlib import Path
from pihier import identity as I,links as L,students as S
B=Path('/n/fs/resemble/homogenizing-science/scratch/cmu-stage06-20261220');D=Path('/n/fs/resemble/homogenizing-science/worktrees/cmu-stage06-1220/reports/schools/cmu-stage06-20261220');WT=D.parents[2]
def load(p):return json.loads(Path(p).read_text())
def fh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
reviewed_code_paths=[WT/'tools/pihier/identity.py',WT/'tests/test_adviser_anchor_parser.py',WT/'tests/test_membership_adviser_anchors.py']
start_code_hashes={str(p):fh(p) for p in reviewed_code_paths}
spec=importlib.util.spec_from_file_location('pihier.independent_native2_identity',B/'native2-code/tools/pihier/identity.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
pop={(pi,z['person']):z for pi,rr in load(B/'candidate/school-data/cmu/derived/students.json').items() for z in rr};pis={z['pi']:z for z in load(B/'candidate/school-data/cmu/derived/pis.json')};facts={(z['pi'],z['person'],z['sha256']):z for z in load(D/'degree-episode-source-facts.v1.json')['typed_pair_dispositions']};diag=load(D/'independent-native2-conservation.json');errors=[];ct=collections.Counter();outcomes=[]
def check(value,why,details=None):
 if not value:errors.append(dict(issue=why,details=details))
for key,row in pop.items():
 names=pis[key[0]]['names']
 for rel in row['relations']:
  if rel.get('years_basis')!='stated_academic_degree_date_point':continue
  src=rel['sources'][0];fact=facts[(*key,src['sha256'])];selected=I._selected_json_advisers(src['quote']);ct['typed_points']+=1
  check(selected==[fact['raw_adviser_field']],'Actual selected value differs',list(key))
  one=dict(row,relations=[rel]);oldbasis=old.adviser_anchor_basis(key[0],one,names,{});newbasis=I.adviser_anchor_basis(key[0],one,names,{})
  if oldbasis:ct['previous_positive_typed_relation_anchors']+=1;check(bool(newbasis),'Existing positive typed anchor lost',list(key))
  if newbasis:ct['new_positive_typed_relation_anchors']+=1
  if I.names_full_form(fact['raw_adviser_field'],names):
   ct['selected_value_literal_target_name_matches']+=1;check(bool(newbasis),'Decoded actual selected adviser field fails literal anchor',list(key))
check(ct['typed_points']==1505,'Whole typed source class count')
for case in diag['source_family_functional_diagnosis']['cases']:
 key=case['pi'],case['person'];row=pop[key];rel=next(z for z in row['relations'] if z.get('years_basis')=='stated_academic_degree_date_point' and any(s['sha256']==case['source_sha256'] for s in z['sources']));result=I.adviser_anchor_basis(key[0],dict(row,relations=[rel]),pis[key[0]]['names'],{})
 check(bool(result),'Encoded-name case not restored',list(key));ct['encoded_string_cases_restored']+=bool(result)
for case in diag['positive_undated_advisory_scope_diagnosis']['cases']:
 key=case['pi'],case['person'];row=pop[key];result=I.adviser_anchor_basis(key[0],row,pis[key[0]]['names'],{})
 check(bool(result),'Positive verified historical advising not retained for identity',list(key));history=[rel for rel in row['relations'] if rel.get('student_period_unproven') and any(src.get('sha256')==case['source_sha256'] for src in rel.get('sources',[]))]
 check(bool(history),'Historical source hold missing',list(key))
 for rel in history:
  one=dict(row,roles=['member'],relations=[rel])
  check(not L.student_role_ok(one) and not L.student_link_role_eligible(one) and not L.student_relation_years(one),'Historical advising hold creates student eligibility',list(key))
 ct['positive_history_cases_restored']+=bool(result)
for key,row in pop.items():
 if not (row['relations'] and all(S.unverified_legacy_context(z) for z in row['relations'])):continue
 ct['all_nonaffirmative_context_records_checked']+=1
 check(I.adviser_anchor_basis(key[0],row,pis[key[0]]['names'],{}) is None,'Unverified context acquired advisory anchor',list(key));check(not L.student_role_ok(row) and not L.student_link_role_eligible(row) and not L.student_relation_years(row),'Unverified context acquired student eligibility',list(key))
check(ct['encoded_string_cases_restored']==231 and ct['positive_history_cases_restored']==21 and ct['all_nonaffirmative_context_records_checked']==537,'Required family counts')
# Independent boundary fixtures preserve all existing weak/research-adviser distinctions.
sha='a'*64
source=dict(url='https://example.edu/record',sha256=sha,quote=json.dumps(dict(name='Advisor(s)',value='Other Person\nExample Professor')),names_pi=True)
base=dict(name='Example Member',roles=['member'],relations=[dict(type='researched_membership',role='member',years=[],student_period_unproven=True,sources=[source])])
check(bool(I.adviser_anchor_basis('Example Professor',base,['Example Professor'],{})),'Verified positive historical research adviser rejected')
for tag in ['unverified','programme','weak','other_adviser','generic_degree','explicit_membership','dated_member','no_period_hold']:
 row=copy.deepcopy(base);rel=row['relations'][0];claims={}
 if tag=='unverified':rel['unverified_legacy_context']=True
 elif tag=='programme':rel['sources'][0]['quote']='Example Member Program: Masters Email contact Academic Advisor: Example Professor'
 elif tag=='weak':rel['weak']='program_adviser'
 elif tag=='other_adviser':rel['sources'][0]['quote']=json.dumps(dict(name='Advisor(s)',value='Different Person'))
 elif tag=='generic_degree':rel['sources'][0]['quote']='Example Member Ph.D. 2015'
 elif tag=='explicit_membership':claims[('Example Professor','Example Member',I._adviser_source_key(rel['sources'][0]))]='explicit_reviewed_membership'
 elif tag=='dated_member':rel['years']=[2026]
 elif tag=='no_period_hold':rel.pop('student_period_unproven')
 check(I.adviser_anchor_basis('Example Professor',row,['Example Professor'],claims) is None,'Boundary changed',tag);ct['negative_boundary_fixtures']+=1
# Parser must select only the actual scalar JSON field and handle all standard escapes.
for value in ['First Adviser\\nExample Professor','First Adviser\nExample Professor','Other Adviser; Ümit V. Çatalyürek','An \\"escaped\\" name, Example Professor']:
 q=json.dumps(dict(name='Advisor(s)',value=value,settings=dict(options=['Bogus Professor'])),ensure_ascii=True);check(I._selected_json_advisers(q)==[value],'JSON literal scalar extraction regression');ct['JSON_escape_fixtures']+=1
for q in ['{"name":"Advisor(s)","value":"unterminated','{"name":"Advisor(s)","value":["Example Professor"]}','{"name":"Advisor(s)","value":null}','{"settings":{"options":["Example Professor"]}}']:
 check(I._selected_json_advisers(q)==[],'Malformed/non-scalar/settings options accepted')
 row=copy.deepcopy(base);row['relations'][0]['sources'][0]['quote']=q
 check(I.adviser_anchor_basis('Example Professor',row,['Example Professor'],{}) is None,'Malformed/non-scalar/settings quote falsely supplies adviser')
 ct['negative_JSON_fixtures']+=1
options=json.dumps(dict(name='Advisor(s)',value='Different Person',settings=dict(options=['Example Professor'])))
row=copy.deepcopy(base);row['relations'][0]['sources'][0]['quote']=options
check(I.adviser_anchor_basis('Example Professor',row,['Example Professor'],{}) is None,'Options value falsely supplies selected adviser')
ct['negative_JSON_options_fixtures']+=1
for path,checksum in start_code_hashes.items():check(fh(path)==checksum,'Reviewed code changed during functional evaluation',path)
result=dict(school='cmu',reviewer='codex-cmu-homes-review-20261220',counts=dict(ct),errors=errors,accepted=not errors,code_bindings=[dict(path=str(WT/'tools/pihier/identity.py'),sha256=fh(WT/'tools/pihier/identity.py')),dict(path=str(WT/'tests/test_adviser_anchor_parser.py'),sha256=fh(WT/'tests/test_adviser_anchor_parser.py')),dict(path=str(WT/'tests/test_membership_adviser_anchors.py'),sha256=fh(WT/'tests/test_membership_adviser_anchors.py'))],SCI_bindings=[dict(path=str(B/'proposed-degree-episode-repairs.combined.v6.json'),sha256=fh(B/'proposed-degree-episode-repairs.combined.v6.json')),dict(path=str(B/'degree-episode-replay.combined.v6.json'),sha256=fh(B/'degree-episode-replay.combined.v6.json'))],scientific_native_or_store_writes=False,qualification='Functional code/source interpretation approval only. Full corrected native build, actual paper/identity conservation, fixed source audits and gates remain required. Original failed Native2 remains preserved.')
Path('/tmp/cmu-adviser-parser-functional-review.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps(result,ensure_ascii=False))
