"""Prove first-trial scientific equivalence and fresh-replay byte reproducibility."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import atlas_paths as P

OUT=Path(os.environ['USC_REPORT'])

def rows(path):return [json.loads(line)for line in gzip.open(path,'rt')]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def keyed(items):return {(r['pi'],r.get('oa')or r.get('work')):r for r in items}

def main():
    first=json.loads((OUT/'private-final-native-result.json').read_text())
    original=Path(first['package_path']);replay=P.data('lab_papers.jsonl.gz','usc')
    canonical=Path(os.environ['USC_CANONICAL_PAPERS'])
    a,b,c=rows(original),rows(replay),rows(canonical)
    assert len(a)==len(b)==len(c)==4195
    assert keyed(a)==keyed(b)==keyed(c),'A paper identity or any record field changed'
    assert b==c,'Fresh independent replay has a different row sequence'
    assert sha(replay)==sha(canonical),'Fresh independent replay has different compressed bytes'
    report=dict(first_trial_native_sha256=first['native_sha256'],canonical_native_sha256=sha(canonical),fresh_native_sha256=sha(replay),all_4195_record_identities_and_all_fields_equal_first_trial=True,fresh_replay_rows_equal_canonical=True,fresh_replay_bytes_equal_canonical=True,first_trial_row_order_differs=a!=c,why='The first private database received recovery records in three source-review batches; canonical replay loaded the same records in one batch. Every scientific field is identical. An independent fresh private database cloned from the canonical recovery input reproduces its row order and compressed native output exactly.',fresh_package_path=str(replay),first_package_path=str(original))
    (OUT/'canonical-replay-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
