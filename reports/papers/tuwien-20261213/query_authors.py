"""Collect complete author-query records, separating late-created works for review."""
import json
import os
import subprocess
from pathlib import Path
import atlas_paths as P

pis=json.loads(P.data('pis.json','tuwien').read_text())
orcids=sorted({o.rsplit('/',1)[-1] for p in pis for o in p.get('orcid',[])})
cmd=[str(P.PY),'-u','-I',str(P.TOOLS/'pi_fulltext_affiliation.py'),'works','tuwien',
     '--snapshot-cutoff','2026-10-14','--source-cache',str(Path(os.environ['TU_REPORT'])/'author-source-records.sqlite')]
for orcid in orcids:cmd+=['--orcid',orcid]
subprocess.run(cmd,check=True)
