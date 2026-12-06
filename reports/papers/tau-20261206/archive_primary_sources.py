"""Retain the original bytes underlying the selected public historical evidence."""
import base64
import collections
import gzip
import hashlib
import json
import os
import sqlite3
import subprocess
import zlib
from pathlib import Path

import atlas_paths as P

OUT=Path(os.environ['TAU_REPORT'])


def main():
    private=Path(os.environ['TAU_PRIVATE_ROOT'])
    canonical=json.loads((private/'.overlay.json').read_text())['main']
    env=dict(os.environ,CS_ATLAS_CODE=canonical)
    for k in ['CS_ATLAS_HIERARCHY','CS_ATLAS_SCHOOLS_TREE','CS_ATLAS_LISTINGS']:env.pop(k,None)
    query='import atlas_paths as P;print(P.data("school-captures.sqlite","tau"))'
    canonical_raw=Path(subprocess.check_output([str(P.PY),'-c',query],env=env,text=True).strip())
    cache=sqlite3.connect((OUT/'history-captures.sqlite').as_uri()+'?mode=ro',uri=True)
    live=sqlite3.connect(canonical_raw.as_uri()+'?mode=ro',uri=True)
    archived=sqlite3.connect(P.data('school-captures.sqlite','tau').as_uri()+'?mode=ro',uri=True)
    doc=json.loads((OUT/'faculty-history-review.json').read_text());sources=collections.defaultdict(list)
    for r in doc['periods']:sources[r['evidence']['sha256']].append(dict(pi=r['pi'],**r['evidence']))
    for group in ['dated_roster_proofs','dated_person_proofs']:
        for r in doc.get(group,[]):sources[r['source']['sha256']].append(dict(pi=r['pi'],**r['source']))
    with gzip.open(OUT/'historical-primary-sources.jsonl.gz','wt') as f:
        for sha,proofs in sorted(sources.items()):
            row=cache.execute('select body from pages where sha256=? and status=200',(sha,)).fetchone()
            if not row:row=live.execute('select raw_zlib from live where sha256=? and status=200',(sha,)).fetchone()
            if not row:
                for p in proofs:
                    row=archived.execute('select raw_zlib from captures where capture_url=?',(p['url'],)).fetchone()
                    if row:break
            assert row,sha
            raw=zlib.decompress(row[0]);assert hashlib.sha256(raw).hexdigest()==sha
            f.write(json.dumps(dict(sha256=sha,proofs=proofs,raw_base64=base64.b64encode(raw).decode()))+'\n')
    print('Archived original public evidence bodies',len(sources))


if __name__=='__main__':main()
