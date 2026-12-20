"""Apply only the exact independently approved sixteen within-lab identities."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import evidence_store as E

OUT=Path.cwd()/'reports/schools/epfl-stage06-20261219'
parser=argparse.ArgumentParser()
parser.add_argument('--proposal',default='proposed-doctoral-within-lab-identities.json')
parser.add_argument('--review',default='independent-doctoral-within-lab-identity-review.json')
parser.add_argument('--receipt',default='within-lab-identity-store-receipt.json')
args=parser.parse_args()
pp=OUT/args.proposal;rp=OUT/args.review;receipt_path=OUT/args.receipt
assert all(path.resolve().is_relative_to(OUT.resolve()) for path in [pp,rp,receipt_path])
p=json.loads(pp.read_text());r=json.loads(rp.read_text());psha=hashlib.sha256(pp.read_bytes()).hexdigest();rsha=hashlib.sha256(rp.read_bytes()).hexdigest()
assert r['decision']=='approve_exact_within_lab_identities'and r['proposal_sha256']==psha
assert set(r['approved_case_ids'])=={c['case_id']for c in p['cases']}and not r['held_case_ids']
assert p['author']!=r['reviewer']and len(p['cases'])>0
assert not [name for name,(old,new)in E.shared_texts('epfl',root=Path.cwd()).items()if old is not None and old!=new]
shared=E.shared_dir(Path.cwd())/'student-identity-review.json';before=json.loads(shared.read_text());others=[x for x in before if x.get('school')!='epfl']
pairs={frozenset((c['decision']['a'][0],c['decision']['b'][0]))for c in p['cases']}
assert len(pairs)==len(p['cases'])
for row in E.find('epfl','student-identity-review.json'):
    d=row[5]
    assert frozenset(((d.get('a')or[''])[0],(d.get('b')or[''])[0]))not in pairs
backup=E.backup(['epfl'])
ids=[]
for case in p['cases']:
    decision=copy.deepcopy(case['decision'])
    assert decision['scope']=='within_lab'and decision['school']=='epfl'
    decision.update(reviewed_by=r['reviewer'],reviewed_on=r['reviewed_on'],independent_review_sha256=rsha,proposal_sha256=psha)
    eid=E.record('epfl','student-identity-review.json',decision,source=str(rp),decided_by=p['author'],reviewed_by=r['reviewer'],shared=True,
        note='Exact frozen within-lab same-thesis identity independently approved. Both source histories, roles and aliases conserved. Original lineage limitations retained. No global/cross-lab merge; refresh private pre-correction probe before date guards.')
    ids.append(dict(case_id=case['case_id'],evidence_id=eid))
changes=[name for name,(old,new)in E.shared_texts('epfl',root=Path.cwd()).items()if old is not None and old!=new]
assert changes==['student-identity-review.json'],changes
exports=E.sync_shared('epfl',root=Path.cwd());assert exports==['student-identity-review.json']
after=json.loads(shared.read_text());assert [x for x in after if x.get('school')!='epfl']==others
receipt=dict(school='epfl',proposal_sha256=psha,independent_review_sha256=rsha,identities_recorded=len(ids),records=ids,
    before_store_backup_sha256=backup['epfl'],shared_exports=exports,other_school_identity_rows_unchanged=True,
    native_rebuilt_or_promoted=False,role_preservation_code_commit='79f1cf158',next_required='Refresh private pre-correction probe after approved identities; freeze and independently review exact temporal postimages.')
receipt_path.write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(dict(identities_recorded=len(ids),evidence_ids=[r['evidence_id']for r in ids],shared_exports=exports,other_schools_unchanged=True)))
