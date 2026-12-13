"""After native cs_related_school.review('bu'), replay this guarded source-conflict judgment.
Use the campaign private_run.py bu <this file>; never route it to canonical data.
Only Seidmann's exact discovery row/addition are changed. Originals are read-only.
"""
import json,hashlib,zlib,copy
import atlas_paths as P,school_web as W
K='bu';NAME='Abraham Seidmann';SID='https://openalex.org/A5083376255'
PDF='https://open.bu.edu/server/api/core/bitstreams/73595483-af4d-4e1b-962b-230bec288620/content'
CURRENT='https://www.bu.edu/questrom/profiles/abraham-avi-seidmann/'
STALE='https://www.bu.edu/hic/people-2/directory/?num=30'
HASHES={PDF:'a0b43899e2a91387bbe5677f9cbbf4172d70e5fe7abc6f9d9b47aa50a9ab2961',CURRENT:'3924198bcef67f61f5ce5741b3f3eb3aa6effac21600ce683ac8a455c082e8d1',STALE:'efc9690828e605239d0caf2c47183f49767687204420ba7402ebf6b3260921be'}
root=P.SCRATCH/'stage2-new-five-20261213'/K;overlay=root/'overlay';rp=P.data_w('cs-related-review.json',K);ap=P.data_w('census-additions.json',K)
for path in [rp,ap,P.data('school-captures.sqlite',K)]:assert path.resolve().is_relative_to(overlay.resolve()),path
c=W.con(K)
for url,sha in HASHES.items():
 x=c.execute('select status,sha256,raw_zlib from live where url=?',(url,)).fetchone();assert x and x[0]==200 and x[1]==sha and hashlib.sha256(zlib.decompress(x[2])).hexdigest()==sha,(url,'exact successful original required')
readhash=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
review=json.load(open(rp));adds=json.load(open(ap));before=dict(review_sha256=readhash(rp),additions_sha256=readhash(ap));other_review=copy.deepcopy([r for r in review['decisions']if not(r['name']==NAME and r.get('source')=='openalex_rule'and r.get('source_id')==SID)]);other_adds=copy.deepcopy([a for a in adds if a['name']!=NAME])
rows=[r for r in review['decisions']if r['name']==NAME and r.get('source')=='openalex_rule'and r.get('source_id')==SID];assert len(rows)==1 and rows[0]['decision']=='accepted';row=rows[0];oldrow=copy.deepcopy(row)
hand=json.load(open(P.data('cs-related-hand.json',K)));old=[e for e in hand if e['name']==NAME and e['url']==PDF and e['sha256']==HASHES[PDF]and e['observed']=='2024'and e['ladder']is True];current=[e for e in hand if e['name']==NAME and e['url']==CURRENT and e['sha256']==HASHES[CURRENT]and e['ladder']is False and e.get('appointment_rank')=='emeritus'];assert len(old)==len(current)==1
conflict=[e for e in row['faculty_evidence']if e['url']==STALE];assert all(e['sha256']==HASHES[STALE]and e['observed'].startswith('2026')and e['ladder']is True for e in conflict)
assert all(e['url']in HASHES for e in row['faculty_evidence']), 'New evidence needs scientific re-review'
row['faculty_evidence']=[{k:e[k]for k in ['unit','url','sha256','observed','quote','ladder','appointment_rank']if k in e}for e in [old[0],current[0]]];row['years_listed']=[2024];row['reason']='Faculty at the printed2024 BU Questrom dissertation ordinary-professor point; the current2026 formal Questrom source states Professor Emeritus. The unqualified2026 HICcard is a documented stale/conflicting role observation and supplies no2026ladder admission. Computing-share eligibility remains independently supported.'
row['appointment_source_conflict_review']=dict(preferred_current=dict(url=CURRENT,sha256=HASHES[CURRENT],appointment_rank='emeritus'),eligible_dated_point=dict(url=PDF,sha256=HASHES[PDF],year=2024),conflicting_undated_card=dict(url=STALE,sha256=HASHES[STALE]),reviewed_by='codex-next5-bu-gmu-author-1213',reviewed_on='2026-12-13',interpretation_limit='No raw observation deleted or relabeled. No continuous period or2026ladder appointment inferred. Replay required after native auto-review.')
aa=[a for a in adds if a['name']==NAME];assert len(aa)==1 and aa[0]['is_pi']is True;a=aa[0];olda=copy.deepcopy(a);a['years_listed']=[2024];a['departments']=['QST'];a['rank']='ladder';a['title_as_listed']=current[0]['quote'];a['sources']=[dict(url=PDF,sha256=HASHES[PDF],quote=old[0]['quote'],kind='unit_listing:QST',observed='2024')]
cs=copy.deepcopy(a['pi_basis'].get('cs_related'));a['pi_basis']=dict(kind='ladder_faculty',url=PDF,sha256=HASHES[PDF],quote=old[0]['quote'],observed='2024',role='Professor of Information Systems at the printed2024 BU Questrom dissertation role point',cs_related=cs);a['appointment_source_conflict_review']=copy.deepcopy(row['appointment_source_conflict_review'])
assert other_review==[r for r in review['decisions']if not(r['name']==NAME and r.get('source')=='openalex_rule'and r.get('source_id')==SID)];assert other_adds==[x for x in adds if x['name']!=NAME]
rp.write_text(json.dumps(review,ensure_ascii=False,indent=1)+'\n');ap.write_text(json.dumps(adds,ensure_ascii=False,indent=1)+'\n');receipt=dict(selector=dict(name=NAME,source='openalex_rule',source_id=SID),before=before,after=dict(review_sha256=readhash(rp),additions_sha256=readhash(ap)),conflicting_original_observations=conflict,pre_correction_review_row=oldrow,pre_correction_addition=olda,exact_originals_unchanged=HASHES,other_review_rows_exactly_conserved=len(other_review),other_additions_exactly_conserved=len(other_adds))
p=root/'seidmann-source-conflict-replay-receipts.json';receipts=json.load(open(p))if p.exists()else[];receipts.append(receipt);p.write_text(json.dumps(receipts,ensure_ascii=False,indent=1)+'\n');print(json.dumps(dict(before=before,after=receipt['after'],eligible_years=[2024],current_rank='emeritus')))
