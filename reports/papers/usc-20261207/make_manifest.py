"""Verify retained primary bytes and publish bounded report/output digests."""
import base64
import gzip
import hashlib
import json
import os
import csv
from pathlib import Path
import atlas_paths as P

OUT=Path(os.environ['USC_REPORT'])

def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb')as f:
        for block in iter(lambda:f.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()

def main():
    originals={}
    for path in sorted((OUT/'primary-originals').glob('*.json.gz')):
        doc=json.load(gzip.open(path,'rt'));digest=hashlib.sha256(base64.b64decode(doc['raw_base64'])).hexdigest()
        assert digest==doc['sha256']==path.name.removesuffix('.json.gz'),path
        originals[str(path.relative_to(OUT))]=dict(sha256=sha(path),raw_response_sha256=digest,url=doc['url'],observed=doc.get('observed'))
    reviewed={}
    for name in ['identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json','census-name-aliases.json']:
        path=P.data(name,'usc');doc=json.loads(path.read_text());reviewed[name]=dict(path=str(path),sha256=sha(path))
        def verify(value):
            if isinstance(value,list):
                for v in value:verify(v)
            if isinstance(value,dict):
                if value.get('original_file'):
                    original=originals[value['original_file']];assert not value.get('sha256')or value['sha256']==original['raw_response_sha256']
                for v in value.values():verify(v)
        verify(doc)
    files=[f for f in OUT.iterdir()if f.is_file()and f.name!='manifest.json'and any(f.name.endswith(ext)for ext in ['.json','.jsonl','.jsonl.gz','.json.gz','.csv','.md','.py','.slurm','.sha256'])]
    for directory in ['native-before','first-passing-trial']:
        files.extend(f for f in(OUT/directory).glob('*')if f.is_file())
    files.extend(OUT/key for key in originals)
    artifacts={str(f.relative_to(OUT)):dict(bytes=f.stat().st_size,sha256=sha(f))for f in sorted(set(files))}
    assert all(v['bytes']<100*1024*1024 for v in artifacts.values()),'Artifact exceeds public repository single-file limit'
    native={name:dict(path=str(P.data(name,'usc')),sha256=sha(P.data(name,'usc')))for name in ['pis.json','lab_papers.jsonl.gz','students.json','student_papers.jsonl.gz','report.json']}
    frozen=P.data('openalex-sweep.sqlite','usc');expected=json.loads((OUT/'receipt.json').read_text())
    assert sha(frozen)==expected['inputs']['openalex-sweep.sqlite']['sha256'],'Frozen institutional source changed'
    # The initial full scan counted the works inside cached response pages. Exact
    # byte equivalence preserves that count; this cache has no individual-works table.
    frozen_count=expected['sweep_works_scanned'];assert frozen_count==130067
    owned=list(csv.DictReader((OUT/'owned-list-publications.csv').open()))
    bibliography=list(csv.DictReader((OUT/'faculty-bibliography-combined-2016-2026.csv').open()))
    retained={u for r in bibliography for u in r.get('owned_list_paper_urls','').split('; ')if u}
    assert {r['paper_url']for r in owned}<=retained,'An owned paper link disappeared'
    reference=OUT/'private-final-native-result.json'
    replay=OUT/'canonical-replay-verification.json'
    if replay.exists():
        proof=json.loads(replay.read_text());assert proof['all_4195_record_identities_and_all_fields_equal_first_trial']and proof['fresh_replay_rows_equal_canonical']and proof['fresh_replay_bytes_equal_canonical']
        assert sha(P.data('lab_papers.jsonl.gz','usc'))==proof['fresh_native_sha256']
    elif reference.exists():assert sha(P.data('lab_papers.jsonl.gz','usc'))==json.loads(reference.read_text())['native_sha256'],'Final native trial changed'
    result=dict(frozen_institutional_source=dict(path=str(frozen),sha256=sha(frozen),works=frozen_count,unchanged_from_initial_collection=True),school='usc',code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),canonical=os.environ.get('USC_CANONICAL')=='1',artifacts=artifacts,primary_originals=originals,reviewed_inputs=reviewed,native_outputs=native,notes=['All enumerated primary-original response bytes match their source SHA256.','Three superseded generic navigation captures lack originals and are never used as faculty or paper evidence.','HTTP paper-link availability was not exhaustively tested. No source holds were bypassed.'])
    (OUT/'manifest.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print('Manifest artifacts',len(artifacts),'verified primary original responses',len(originals),flush=True)

if __name__=='__main__':main()
