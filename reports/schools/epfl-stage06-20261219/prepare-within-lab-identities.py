"""Freeze exact same-thesis within-lab identity proposals; scientific store unchanged."""
import collections
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import atlas_paths as P
from pihier import students
from schema_check import validate

BASE=P.SCRATCH/'epfl-stage06-20261219'
REPORT=Path.cwd()/'reports/schools/epfl-stage06-20261219'


def digest(row):
    return hashlib.sha256(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def main():
    fp=REPORT/'independent-doctoral-doi-bridge-review.json';facts=json.loads(fp.read_text())
    native=json.loads(P.data('students.json','epfl').read_text())
    probe_path=BASE/'all-member-preimages.json';probe=json.loads(probe_path.read_text())
    pre={(r['pi'],r['student']):r['pre_correction_member']for r in probe['members']}
    proposals=[]
    for case in facts['cases']:
        collisions=case['same_lab_collision_checks']
        if not collisions:continue
        assert len(collisions)==1
        other=collisions[0];a=pre[case['pi'],case['student']];b=pre[case['pi'],other['student']]
        evidence=[]
        for chain in case['chains']:
            for anchor in chain['verified_original_owned_anchors']:
                for quote in [anchor['quote'],anchor['heading']]:
                    item=dict(url=anchor.get('capture_url')or anchor['source_url'],sha256=anchor['sha256'],quote=quote)
                    if item not in evidence:evidence.append(item)
            for recapture in chain['context_provenance_checks']:
                if not recapture.get('target_thesis_record_verified_in_cited_bytes'):continue
                source=copy.deepcopy(recapture['source_metadata'])
                if source.get('quote'):
                    source['url']=source.get('capture_url')or source['url']
                    if source not in evidence:evidence.append(source)
        decision=dict(school='epfl',scope='within_lab',pi=case['pi'],a=[a['person'],a['name']],b=[b['person'],b['name']],
            verdict='same_person',canonical_name=a['name'],
            reason='Same existing lab record and uniquely identified EPFL doctoral thesis: exact existing thesis title, indexed doctoral DOI and owned PI thesis anchor bind these two source forms. Preserve all roles, relations, aliases and scoped IDs. No global or cross-lab identity merge.',
            evidence=evidence,source_facts_sha256=hashlib.sha256(fp.read_bytes()).hexdigest(),
            source_chain_case_index=case['case_index'],source_chains=case['chains'],
            reference_preimages_not_runtime_guards=dict(a_sha256=digest(a),b_sha256=digest(b)))
        proposals.append(dict(case_id=f"{case['pi']}|{a['person']}|{b['person']}",decision=decision,
            pre_correction_a=copy.deepcopy(a),pre_correction_b=copy.deepcopy(b),
            current_native_a=next(r for r in native[case['pi']]if r['person']==a['person']),
            current_native_b=next(r for r in native[case['pi']]if r['person']==b['person'])))
    assert len(proposals)==16
    existing_path=P.data('student-identity-review.json',root=Path.cwd());existing=json.loads(existing_path.read_text())
    expected={frozenset((p['decision']['a'][0],p['decision']['b'][0]))for p in proposals}
    assert len(expected)==16
    assert not any(x.get('school')=='epfl'and frozenset((x.get('a')or[''])[0:1]+(x.get('b')or[''])[0:1])in expected for x in existing)
    fixture=BASE/'within-lab-identity-proposal-validation'
    fixture_file=P.data_w('student-identity-review.json',root=fixture)
    assert fixture_file.resolve().is_relative_to(fixture.resolve())
    fixture_file.write_text(json.dumps(existing+[p['decision']for p in proposals],ensure_ascii=False))
    stu=collections.defaultdict(dict)
    for (pi,pid),member in pre.items():stu[pi][pid]=copy.deepcopy(member)
    before=copy.deepcopy(stu);count=students.identity_review(SimpleNamespace(here=fixture,school='epfl'),stu)
    assert count==16,count
    changed_pis={p['decision']['pi']for p in proposals}
    assert all(stu[pi]==members for pi,members in before.items()if pi not in changed_pis)
    assert sum(map(len,before.values()))-sum(map(len,stu.values()))==16
    for p in proposals:
        d=p['decision'];merged=next(r for r in stu[d['pi']].values()if d['a'][0]in {r['person'],*r.get('merged',[])}and d['b'][0]in {r['person'],*r.get('merged',[])})
        assert set(merged['roles'])==set(p['pre_correction_a'].get('roles')or[])|set(p['pre_correction_b'].get('roles')or[])
        assert len(merged['relations'])==len(p['pre_correction_a']['relations'])+len(p['pre_correction_b']['relations'])
        p['predicted_merged_pre_correction_member']=merged
    errors=validate([p['decision']for p in proposals],json.loads(Path('schemas/student-identity-review.schema.json').read_text()))
    assert not errors,errors[:5]
    out=REPORT/'proposed-doctoral-within-lab-identities.json'
    out.write_text(json.dumps(dict(school='epfl',author='codex-epfl-stage06-20261219',status='frozen_pending_independent_exact_review',
        scientific_store_changed=False,source_facts_sha256=hashlib.sha256(fp.read_bytes()).hexdigest(),
        preimage_probe_sha256=hashlib.sha256(probe_path.read_bytes()).hexdigest(),cases=proposals,
        validation=dict(schema_errors=0,in_memory_merges=16,roles_and_relations_conserved=True,other_labs_unchanged=True)),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),cases=len(proposals),sha256=hashlib.sha256(out.read_bytes()).hexdigest())))


if __name__=='__main__':main()
