"""Bind SNU native outputs and preserve the complete previously admitted fact set."""
import collections
import importlib.util
import json
import os
from pathlib import Path
import hashlib

import atlas_paths as P

source = Path(__file__).with_name('preservation.py')
spec = importlib.util.spec_from_file_location('preservation', source)
preserve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preserve)
root = P.SCRATCH / 'snu-papers-20261209'
folder = P.data('pis.json', 'snu').parent
check = preserve.compare(root / 'canonical-before/snu', folder, P.data('dblp-dump-persons-school.json.gz', 'snu'))
F = preserve._module()
pis = F.read(folder / 'pis.json')
papers = F.read(folder / 'lab_papers.jsonl.gz')
baseline = {p['pi']: p for p in F.read(root / 'canonical-before/snu/pis.json')}
review = F.read(root / 'identity-application.json')
for p in pis:
    approved = {r['pid'] for r in review['strong_dblp'].get(p['pi'], [])}
    assert set(p['dblp']) <= set(baseline[p['pi']]['dblp']) | approved, ('Unreviewed native PID', p['pi'], p['dblp'])
    approved_oa = set((review['openalex'].get(p['pi']) or {}).get('openalex', []))
    assert set(p['reviewedOpenAlex']) <= set(baseline[p['pi']]['reviewedOpenAlex']) | approved_oa, ('Unreviewed native OpenAlex ID', p['pi'])
assert len(pis) == len(baseline), 'This paper recovery must preserve every native PI role.'
if review.get('held_openalex_clusters'):
    import gzip
    persons = json.load(gzip.open(P.data('dblp-dump-persons-school.json.gz', 'snu'), 'rt'))['persons']
    for name in review['held_openalex_clusters']:
        p = next(p for p in pis if p['pi'] == name)
        assert not p['reviewedOpenAlex'] and not p['orcid'], 'Held broad anchors must not propagate.'
        owned = [pub for pid in p['dblp'] for pub in persons[pid]['pubs']]
        owned_dois = {doi.lower() for pub in owned for doi in pub['dois']}
        owned_titles = {preserve.base._title(pub['title']) for pub in owned}
        for row in papers:
            if row['pi'] == name:
                assert (row.get('doi') or '').lower() in owned_dois or preserve.base._title(row['title']) in owned_titles, ('Unowned paper from held author cluster', row)
counts = collections.Counter(r['pi'] for r in papers)
schema = json.loads((root / 'native-validation.json').read_text())
outputs = {}
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
             'report.json', 'home-departments-school.json', 'census-faculty.json',
             'dblp-ids.json', 'homepage-identity.json', 'dblp-dump-persons-school.json.gz',
             'dblp-dump-pages-school.json.gz', 'dblp-recovered.jsonl.gz', 'labpage-recovered.jsonl.gz', 'pi-works.sqlite'):
    path = P.data(name, 'snu')
    if path.exists():
        outputs[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
result = dict(school='snu', native_job=os.environ.get('SLURM_JOB_ID'),
              code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),
              labs=len(pis), labs_with_papers=len(counts), lab_paper_links=len(papers),
              preservation=check, schema=schema, outputs=outputs,
              status='pass' if not check['missing'] and not schema['violations'] else 'needs review')
producer = F.read(folder / 'report.json').get('provenance') or {}
result['output_producing_provenance'] = {k: producer[k] for k in ('at', 'code') if k in producer}
result['source_corrections_sha256'] = hashlib.sha256(Path(__file__).with_name('source-corrections.json').read_bytes()).hexdigest()
(root / 'native-receipt.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k not in ('preservation', 'schema', 'outputs', 'output_producing_provenance')}))
assert not check['missing'], check['missing']
assert not schema['violations']
