"""Bind native outputs and compare complete admitted facts with the frozen baseline."""
import collections
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

import atlas_paths as P

school = sys.argv[1]
root = P.SCRATCH / 'four-schools-integrate-20261208'
source = Path(__file__).resolve().parents[3] / 'reports/schools/seu-stage5-close-20261208/positive_facts.py'
spec = importlib.util.spec_from_file_location('positive_facts', source)
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
folder = P.data('pis.json', school).parent
old = F.facts(root / 'canonical-before' / school)
new = F.facts(folder)
missing = {k: sorted(old[k] - new[k]) for k in old if old[k] - new[k]}
# Title/date projections can improve; retain every old exact work identifier in its PI.
# The full missing sets are retained and must be inspected before promotion.
native = F.read(folder / 'pis.json')
papers = F.read(folder / 'lab_papers.jsonl.gz')
counts = collections.Counter(r['pi'] for r in papers)
validation = json.loads((root / f'{school}-rebuild-validation.json').read_text())
outputs = {}
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
             'report.json', 'home-departments-school.json', 'census-faculty.json',
             'dblp-ids.json', 'homepage-identity.json', 'dblp-dump-persons-school.json.gz',
             'dblp-dump-pages-school.json.gz', 'dblp-recovered.jsonl.gz', 'labpage-recovered.jsonl.gz'):
    path = P.data(name, school)
    if path.exists():
        outputs[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
result = dict(school=school, job=os.environ.get('SLURM_ARRAY_JOB_ID'),
              native_job=os.environ.get('SLURM_JOB_ID'), code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),
              labs=len(native), labs_with_papers=len(counts), lab_paper_links=len(papers),
              missing_facts=missing, before={k: len(v) for k, v in old.items()},
              after={k: len(v) for k, v in new.items()}, schema=validation, outputs=outputs,
              status='pass' if not missing and not validation['violations'] else 'needs review')
(root / f'{school}-rebuild-receipt.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k not in ('outputs', 'schema', 'missing_facts')}))
assert not missing, ('Admitted facts missing; inspect complete receipt', school, {k: len(v) for k, v in missing.items()})
assert not validation['violations']
