"""Retain per-lab counts, paper conservation, and exact native gate results."""
import collections
import csv
import gzip
import json
import os
from pathlib import Path
import atlas_paths as P
from stage_gate import g4, g5

out = Path(os.environ['TU_REPORT'])
def papers(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]
pis = json.loads(P.data('pis.json', 'tuwien').read_text())
rows = papers(P.data('lab_papers.jsonl.gz', 'tuwien'))
before = papers(out / 'before-lab_papers.jsonl.gz')
counts = collections.Counter(r['pi'] for r in rows)
old = {(r['pi'], r.get('oa'), r.get('title')) for r in before}
new = {(r['pi'], r.get('oa'), r.get('title')) for r in rows}
result = dict(labs=len(pis), labs_with_papers=len(counts), lab_paper_links=len(rows),
              unique_papers=len({r.get('oa') or r.get('doi') or r['title'] for r in rows}),
              missing_original_links=[list(x) for x in sorted(old-new)],
              gates={str(stage): {'errors': fn('tuwien')[0], 'counts': fn('tuwien')[1]} for stage,fn in [(4,g4),(5,g5)]})
(out / 'trial-summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
with (out / 'labs.csv').open('w') as stream:
    writer=csv.writer(stream);writer.writerow(['pi','paper_links','dblp','orcid','openalex'])
    for pi in pis: writer.writerow([pi['pi'],counts[pi['pi']],';'.join(pi.get('dblp',[])),';'.join(pi.get('orcid',[])),';'.join(pi.get('reviewedOpenAlex',[]))])
print(json.dumps(result,ensure_ascii=False),flush=True)
