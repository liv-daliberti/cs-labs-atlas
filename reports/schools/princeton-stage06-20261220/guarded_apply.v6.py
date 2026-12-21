"""Review-gated finite Princeton evidence-store proposal runner; defaults to read-only check.

Run with CS_ATLAS_CODE=<bound candidate code root> PYTHONPATH=tools atlas-python this.py PLAN.
--apply additionally requires --review-receipt JSON and the exact restored archive input.
No network, restore, build, audit or credential code is present.
Each API mutation is separately transactional; an interrupted batch fails closed on changed
preimages and requires an explicit newly reviewed recovery proposal (no silent replay).
"""
import argparse,hashlib,json,os,sqlite3
from pathlib import Path
import atlas_paths as P
import evidence_store as E

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def H(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def need(v,msg):
 if not v:raise RuntimeError(msg)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('proposal',type=Path);ap.add_argument('--apply',action='store_true');ap.add_argument('--review-receipt',type=Path);ap.add_argument('--journal',type=Path);ap.add_argument('--proposal-sha256');ap.add_argument('--review-sha256');ap.add_argument('--backup-dir',type=Path);args=ap.parse_args()
 plan=json.loads(args.proposal.read_text());ph=sha(args.proposal);b=plan['bindings'];candidate=Path(b['candidate_root']).resolve();sp=E.store_path('princeton')
 need(Path(os.environ.get('CS_ATLAS_CODE','')).resolve()==candidate,'Set exact private candidate CS_ATLAS_CODE; canonical writes forbidden')
 need(not os.environ.get('CS_ATLAS_EVIDENCE_DIR'),'Authoritative default evidence store required; private SCI clones forbidden')
 need(sp.resolve()==Path(b['store_resolved_path']) and sp.resolve()==(P.store('princeton')/'evidence.sqlite').resolve(),'Unexpected authoritative evidence-store route')
 for name in ['source102','baseline50','native_students','native_PIs','proposal_file','acceptance_file','compiler','evidence_API','apply_helper']:
  x=b[name];need(sha(x['path'])==x['sha256'],f'Changed bound input: {name}')
 need(sha(__file__)==b['apply_helper']['sha256'],'Runner differs from reviewed helper')
 a=json.loads(Path(b['source102']['path']).read_text());base=json.loads(Path(b['baseline50']['path']).read_text());rawcount=0
 for c in a['cases']:
  s=c['source'];raw=Path(s['raw_path']).read_bytes();need(hashlib.sha256(raw).hexdigest()==s['sha256'],'Changed proposal raw source')
  for q in s['quote_excerpts']:need(raw[q['start_byte']:q['end_byte']].decode(q['encoding'])==q['text'],'Changed literal proposal quote');rawcount+=1
 for c in base['cases']:
  if c['sample_index_zero_based']not in[17,49]:continue
  f=c['source_facts'][0];s=f['metadata']['literal_source'];raw=Path(f['raw_receipts'][0]['raw_path']).read_bytes();need(hashlib.sha256(raw).hexdigest()==s['sha256'],'Changed baseline raw source')
  for q in s['quote_excerpts']:need(raw[q['start_byte']:q['end_byte']].decode(q['encoding'])==q['text'],'Changed literal baseline quote');rawcount+=1
 con=sqlite3.connect(f'file:{sp}?mode=ro',uri=True)
 rows={i:dict(layer=n,scope=scope,container=ci,seq=seq,record=json.loads(r))for i,n,scope,ci,seq,r in con.execute('select e.id,l.name,l.scope,e.container,e.seq,e.record from evidence e join layer l on l.layer_id=e.layer_id')}
 layers=E.load_layers_con(con,sp);con.close()
 for op in plan['operations']:
  r=rows.get(op['evidence_id']);need(r is not None and r['layer']==op['layer'] and r['scope']==op['scope'],'Missing/wrong scoped evidence row')
  need(H(r['record'])==op['before_record_sha256']==H(op['before_record']),f'Changed record preimage: {op["id"]}')
  need(op['scope']=='school','This proposal has no shared-layer writes')
  if op['action']=='supersede':need(H(op['record'])==op['after_record_sha256'],'Bad proposed record hash')
  else:need(op['action']=='retract','Unsupported mutation action')
 for r in plan['protected_untouched_store_records']:need(H(rows[r['evidence_id']]['record'])==r['record_sha256'],'Unrelated source decision changed')
 for x in plan['protected_shared_views']:need(sha(x['path'])==x['sha256'],'Nonschool/shared view changed')
 for r in plan['protected_paper_records']:need(H(rows[r['evidence_id']]['record'])==r['record_sha256'],'Accepted paper store row changed')
 add=json.loads(Path(b['proposal_file']['path']).read_text());expected=plan['expected_postimage'];need(H(add['papers'])==expected['paper_array_sha256'],'Paper array changed')
 need(sha(expected['additions_path'])==expected['additions_sha256'],'Expected additions bytes changed')
 # Refuse incidental materialization of any other store layer on sync.
 wt=Path(b['worktree_root']).resolve()
 need(wt==Path('/n/fs/resemble/homogenizing-science/worktrees/princeton-stage06-1220').resolve(),'Unexpected owned Princeton WT root')
 for targetroot in [wt,candidate]:
  sd=E.school_dir('princeton',targetroot)
  for n,e in layers.items():
   if e['scope']=='school':
    f=sd/n;vb=next(x for x in plan['export_view_preimages']if x['path']==str(f))
    need(f.exists()==vb['exists'],'Changed view existence: '+str(f))
    if f.exists():need(sha(f)==vb['sha256'] and f.read_text()==E.render(e),'Preexisting store/view drift: '+str(f))
 import copy
 predicted=copy.deepcopy(layers)
 for op in plan['operations']:
  old=rows[op['evidence_id']]; changed=[]
  for r in predicted[op['layer']]['rows']:
   if (r[0],r[1])==(old['container'],old['seq']):
    if op['action']=='supersede':changed.append((*r[:4],op['record']))
   else:changed.append(r)
  predicted[op['layer']]['rows']=changed
 need(hashlib.sha256(E.render(predicted['labpage-additions.json']).encode()).hexdigest()==expected['additions_sha256'],'Renderer does not reproduce reviewed additions postimage')
 old_acc=json.loads(Path(b['acceptance_file']['path']).read_text());new_acc=json.loads(E.render(predicted['labpage-acceptance.json']))
 need(new_acc['students']==old_acc['students'] and new_acc['papers']==old_acc['papers'],'Acceptance decisions must remain exactly unchanged')
 need(new_acc['additions_sha256']==expected['additions_sha256'],'Paper acceptance postimage hash binding wrong')
 arc=plan['archive_precondition'];arp=Path(arc['path']);archive_ready=arp.is_file() and arp.stat().st_size==arc['bytes'] and sha(arp)==arc['sha256']
 result=dict(proposal_sha256=ph,read_only=not args.apply,operations_preflighted=len(plan['operations']),literal_quote_fragments_checked=rawcount,protected_paper_rows=len(plan['protected_paper_records']),archive_exact_input_ready=archive_ready,scientific_writes=0)
 if not args.apply:print(json.dumps(result,indent=2));return
 need(archive_ready,'Exact archive input not recovered; no scientific writes permitted')
 need(args.proposal_sha256==ph,'Explicit exact proposal SHA256 required for apply')
 need(args.review_receipt is not None,'Separate independent source review receipt required')
 need(args.review_sha256==sha(args.review_receipt),'Explicit exact independent review SHA256 required')
 review=json.loads(args.review_receipt.read_text());need(review.get('proposal_sha256')==ph and review.get('status')=='approved','Receipt does not approve exact proposal bytes')
 need(isinstance(review.get('reviewer'),str) and review['reviewer'].strip() and review['reviewer']!=plan['author'],'Reviewer must be distinct from repair author')
 for k in ['sources_read','guards_checked','paper_preservation_checked']:need(review.get(k)is True,'Independent receipt missing '+k)
 need(set(review.get('reviewed_operation_ids',[]))=={o['id']for o in plan['operations']},'Independent review must cover every operation, including holds/restamp')
 need(args.journal is not None and candidate.parent in args.journal.resolve().parents and not args.journal.exists(),'New private execution journal path required')
 need(args.backup_dir is not None and candidate.parent in args.backup_dir.resolve().parents and not args.backup_dir.exists(),'New bound-scratch backup directory required')
 backup_path,backup_sha,backup_bytes=E.backup_one('princeton',args.backup_dir)
 need(sha(backup_path)==backup_sha,'Authoritative backup digest mismatch')
 journal=dict(backup=dict(path=str(backup_path),sha256=backup_sha,bytes=backup_bytes),proposal_sha256=ph,review_receipt_sha256=sha(args.review_receipt),archive_sha256=arc['sha256'],completed=[],status='running')
 def save():args.journal.write_text(json.dumps(journal,ensure_ascii=False,indent=2)+'\n')
 save()
 for op in plan['operations']:
  kw=dict(source=op['source'],decided_by=plan['author'],reviewed_by=review['reviewer'],note=op['note'])
  if op['action']=='supersede':E.record('princeton',op['layer'],op['record'],supersede=op['evidence_id'],**kw)
  else:E.retract('princeton',op['layer'],op['evidence_id'],**kw)
  journal['completed'].append(op['id']);save()
 journal['sync_changed']={str(targetroot):E.sync('princeton',root=targetroot)for targetroot in [wt,candidate]}
 for targetroot in [wt,candidate]:
  for n,e in predicted.items():
   if e['scope']=='school':need((E.school_dir('princeton',targetroot)/n).read_text()==E.render(e),'Unexpected exported view postimage')
 need(sha(b['proposal_file']['path'])==expected['additions_sha256'],'Unexpected final additions rendering')
 final=json.loads(Path(b['proposal_file']['path']).read_text());need(H(final['papers'])==expected['paper_array_sha256'],'Accepted papers changed after application')
 facc=json.loads(Path(b['acceptance_file']['path']).read_text());need(facc['papers']==old_acc['papers'] and facc['students']==old_acc['students'],'Acceptance changed after application')
 aftercon=sqlite3.connect(f'file:{sp}?mode=ro',uri=True)
 afterrows={i:json.loads(r)for i,r in aftercon.execute('select id,record from evidence')};aftercon.close()
 for r in plan['protected_untouched_store_records']:need(H(afterrows[r['evidence_id']])==r['record_sha256'],'Unrelated decision changed during apply')
 for x in plan['protected_shared_views']:need(sha(x['path'])==x['sha256'],'Shared/nonschool view changed during apply')
 for op in plan['operations']:
  if op['action']=='retract':need(op['evidence_id']not in afterrows,'Retraction not reflected in authoritative store')
  else:need(H(afterrows[op['evidence_id']])==op['after_record_sha256'],'Authoritative postimage differs')
 journal['status']='completed_no_build_or_audit';save();result.update(scientific_writes=len(plan['operations']),journal=str(args.journal));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
