"""Measure recovered Brown papers and require preservation of original records."""
import collections
import csv
import gzip
import json
import os
from pathlib import Path

import atlas_paths as P
import stage_gate


def papers(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


out = Path(os.environ['BROWN_REPORT'])
pis = json.loads(P.data('pis.json', 'brown').read_text())
before_pis = json.loads((out / 'before-pis.json').read_text())
assert {p['pi'] for p in pis} == {p['pi'] for p in before_pis}
rows = papers(P.data('lab_papers.jsonl.gz', 'brown'))
before = papers(out / 'before-lab_papers.jsonl.gz')
old = {(r['pi'], r['oa']) for r in before}
new = {(r['pi'], r['oa']) for r in rows}
counts = collections.Counter(r['pi'] for r in rows)
result = dict(labs=len(pis), labs_with_papers=len(counts), lab_paper_links=len(rows),
              unique_works=len({r['oa'] for r in rows}),
              missing_original_links=[list(x) for x in sorted(old - new)],
              labs_without_papers=[p['pi'] for p in pis if not counts[p['pi']]],
              gates={str(stage): stage_gate.evaluate('brown', stage) for stage in range(6)})
(out / os.environ.get('BROWN_MEASUREMENT_NAME', 'trial-summary.json')).write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
with (out / 'labs.csv').open('w') as stream:
    writer = csv.writer(stream)
    writer.writerow(['pi', 'paper_links', 'dblp', 'orcid', 'openalex'])
    for pi in pis:
        writer.writerow([pi['pi'], counts[pi['pi']], ';'.join(pi.get('dblp') or []),
                         ';'.join(pi.get('orcid') or []), ';'.join(pi.get('reviewedOpenAlex') or [])])
print(json.dumps({k: v for k, v in result.items() if k != 'gates'}, ensure_ascii=False), flush=True)
assert not old - new, 'Original Brown paper links missing; inspect before adoption'
