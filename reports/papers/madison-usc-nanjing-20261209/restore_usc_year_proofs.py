"""Restore only exact prior contemporaneous faculty observations, never intervals."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location('_usc_prior_fact_helpers',Path(__file__).with_name('restore_usc_periods.py'))
facts=importlib.util.module_from_spec(spec)
spec.loader.exec_module(facts)
P=facts.P


def main(source,originals,worktree,apply=False):
    root=P.SCRATCH/'madison-usc-nanjing-20261209'
    assert P.CODE.resolve()==(root/'private-usc').resolve()
    path=P.data('census-overrides-school.json','usc')
    current=json.loads(path.read_text());old=json.loads(source.read_text());after=copy.deepcopy(current)
    additions=[]
    for name,row in old.items():
        for proof in row.get('year_proofs')or[]:
            if proof in (current.get(name)or{}).get('year_proofs',[]):
                continue
            assert proof.get('reviewed_by') and proof.get('observed') and proof.get('rank')=='ladder'
            verified=facts.original_proof(proof,originals)
            assert verified['literal_quote_matches'],verified
            after.setdefault(name,{}).setdefault('year_proofs',[]).append(proof)
            additions.append(dict(pi=name,year_proof=proof,original_evidence=verified))
    packet=dict(status='Exact prior calendar-year faculty observations; no new dates or appointment interval',
                source=dict(path=str(source),sha256=facts.sha(source)),before_sha256=facts.sha(path),
                additions=additions,applied=False)
    if apply:
        branch=P.reviewed_path('census-overrides-school.json','usc',code=worktree)
        assert facts.sha(path)==facts.sha(branch)
        for name,row in current.items():
            for field,value in row.items():
                if field!='year_proofs':
                    assert after[name][field]==value,(name,field)
                else:
                    assert all(item in after[name][field]for item in value)
        before=root/'usc-overrides-before-year-proof-restoration.json'
        assert not before.exists()
        before.write_bytes(path.read_bytes())
        encoded=json.dumps(after,ensure_ascii=False,indent=1)+'\n'
        path.write_text(encoded);branch.write_text(encoded)
        packet.update(applied=True,after_sha256=facts.sha(path))
    (root/'usc-year-proof-restoration.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(additions=len(additions),applied=packet['applied'])))
    for row in additions:
        print(row['pi'],row['year_proof']['observed'],row['year_proof']['url'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-file',required=True,type=Path)
    parser.add_argument('--originals',required=True,type=Path)
    parser.add_argument('--worktree',required=True,type=Path)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    main(args.source_file,args.originals,args.worktree,args.apply)
