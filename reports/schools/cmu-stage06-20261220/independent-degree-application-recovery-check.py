import json,hashlib,sqlite3,subprocess,os
from pathlib import Path
import evidence_store as E
B=Path('/n/fs/resemble/homogenizing-science/scratch/cmu-stage06-20261220');WT=Path('/n/fs/resemble/homogenizing-science/worktrees/cmu-stage06-1220');PIN='a1103f44a41456f4b7d78c1d5bc71878e51a29df'
def load(p):return json.loads(Path(p).read_text())
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def fh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ro(path):return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
E.connect=ro
assert not os.environ.get('CS_ATLAS_EVIDENCE_DIR')
p=B/'proposed-degree-episode-repairs.combined.v6.json';a=WT/'reports/schools/cmu-stage06-20261220/independent-degree-exact-review.v6.json';v=B/'degree-episode-replay.combined.v6.json';cp=B/'degree-episode-application-receipt.v6.checkpoint.json';c=load(cp);proposal=load(p);decisions=[z['after_decision'] for z in proposal['cases']]
assert c['proposal_sha256']==fh(p) and c['approval_sha256']==fh(a) and c['preview_sha256']==fh(v)
assert len(c['operations'])==len(decisions)==2901
assert fh(c['backup_before']['path'])==c['backup_before']['sha256']
live=E.store_path('cmu');lc=ro(live);bc=ro(c['backup_before']['path'])
oldrows={r[0]:r for r in bc.execute('SELECT * FROM evidence')};newrows={r[0]:r for r in lc.execute('SELECT * FROM evidence')}
assert all(newrows[k]==z for k,z in oldrows.items())
inserted_ids=set(newrows)-set(oldrows)
assert inserted_ids=={z['evidence_id'] for z in c['operations']}
rows=E.find('cmu','student-corrections.json');indexed={z[0]:z for z in rows}
assert len(rows)==len(c['original_shared_evidence_ids'])+2901==2903
for i,(operation,decision) in enumerate(zip(c['operations'],decisions)):
 assert operation['index']==i and operation['pi']==decision['pi'] and operation['student']==decision['student'] and operation['action']==decision['action']
 assert operation['decision_sha256']==digest(decision)
 assert indexed[operation['evidence_id']][5]==decision
assert [z[0] for z in rows[:2]]==c['original_shared_evidence_ids']
assert [z[5] for z in rows[2:]]==decisions
current_rendered={n:hashlib.sha256(text.encode()).hexdigest() for n,text in E.rendered('cmu').items()}
assert current_rendered==c['protected_managed_layer_sha256']
view_changes={};noncmu_counts={}
for root in [WT,B/'candidate']:
 changes=[name for name,(cur,new) in E.shared_texts('cmu',root=root).items() if cur!=new];assert not changes;view_changes[str(root)]=changes
 for name,(cur,new) in E.shared_texts('cmu',root=root).items():
  old=subprocess.check_output(['git','show',PIN+':hierarchy/reviewed/'+name],cwd=WT)
  if name!='student-corrections.json':assert cur.encode()==old
  else:
   doc=json.loads(cur);before=json.loads(old);assert [z for z in doc if z.get('school')!='cmu']==[z for z in before if z.get('school')!='cmu'];assert [z for z in doc if z.get('school')=='cmu']==[indexed[k][5] for k in c['original_shared_evidence_ids']]+decisions;noncmu_counts[str(root)]=sum(z.get('school')!='cmu' for z in doc)
branch=E.shared_dir(WT)/'student-corrections.json';private=E.shared_dir(B/'candidate')/'student-corrections.json'
assert fh(branch)==fh(private)
assert fh(B/'candidate/school-data/cmu/derived/students.json')==proposal['bindings'][4]['sha256']
result=dict(school='cmu',reviewer='codex-cmu-homes-review-20261220',decision='independently_verified_complete_application_no_E_record_retry',checkpoint_sha256=fh(cp),proposal_sha256=fh(p),approval_sha256=fh(a),preview_sha256=fh(v),new_decisions=2901,old_shared_correction_rows=2,live_all_old_evidence_rows_preserved=len(oldrows),exact_new_evidence_rows=len(inserted_ids),protected_rendered_layers=len(current_rendered),all_new_decisions_and_checkpoints_exact=True,all_old_evidence_rows_exact=True,other_shared_exports_unchanged=True,non_cmu_slice_counts=noncmu_counts,shared_views_fresh=view_changes,branch_corrections_sha256=fh(branch),private_corrections_sha256=fh(private),private_is_symlink=private.is_symlink(),private_resolved_path=str(private.resolve()),native_students_unchanged=True,scientific_native_or_store_writes_by_reviewer=False,qualification='E.record completed all approved operations. Linked compatibility views can make a second sync return no changed files while both exports are already fresh. No decision retry, rollback, new source assertion or approval change is warranted.')
Path('/tmp/cmu-degree-application-recovery-independent.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

# Verify the separately written completion receipt and consistent after backup.
receipt_path=B/'degree-episode-application-receipt.v6.json'
receipt=load(receipt_path)
for name,value in c.items():
 assert receipt[name]==value,name
assert receipt['applied']==2901 and receipt['recovery_scientific_writes']==0
assert receipt['native_outputs_written'] is False
assert receipt['branch_changed']==['student-corrections.json'] and receipt['private_changed']==[]
assert receipt['private_view_linked_to_checkout'] is True
assert receipt['original_application_job_result'].startswith('FAILED 1:0')
assert fh(receipt['backup_after']['path'])==receipt['backup_after']['sha256']
ac=ro(receipt['backup_after']['path'])
tables=[z[0] for z in ac.execute("SELECT name FROM sqlite_master WHERE type='table'")]
assert set(tables)=={z[0] for z in lc.execute("SELECT name FROM sqlite_master WHERE type='table'")}
for table in tables:
 escaped='"'+table.replace('"','""')+'"'
 assert sorted(map(repr,ac.execute('SELECT * FROM '+escaped)))==sorted(map(repr,lc.execute('SELECT * FROM '+escaped))),table
assert receipt['branch_corrections_sha256']==receipt['private_corrections_sha256']==fh(branch)
print(json.dumps(dict(final_receipt_sha256=fh(receipt_path),after_backup_sha256=receipt['backup_after']['sha256'],after_backup_tables_exact=len(tables),recovery_scientific_writes=0)))
