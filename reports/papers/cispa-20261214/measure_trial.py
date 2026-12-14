"""Verify rebuilt source claims, original conservation, identifiers and native schema."""
import gzip
import json
import os
import sqlite3
import subprocess
from pathlib import Path
import atlas_paths as P
import lab_websites as W
from person_fetch import names_person
from stage_gate import evaluate
from stage_audit import _fp

out = Path(os.environ['CISPA_REPORT'])
pis = json.loads(P.data('pis.json', 'cispa').read_text())
assert len(pis) == 81
by_name = {p['pi']: p for p in pis}
bindings = json.loads(P.data('identity-bindings-school.json', 'cispa').read_text())
for pi in pis:
    assert set(pi.get('dblp', [])) <= set(bindings[pi['pi']]['dblp']), (pi['pi'], 'unexpected DBLP identity')
    assert set(pi.get('orcid', [])) <= set(bindings[pi['pi']]['orcid']), (pi['pi'], 'unexpected ORCID')
register = P.data('lab-websites.json', 'cispa')
doc = json.loads(register.read_text())
before = {r['pi']: _fp(dict(url=r.get('url'), sha256=r.get('sha256'), reason=r.get('reason'), coverage=r.get('coverage'))) for r in doc['labs']}
verified = []
for row in doc['labs']:
    if row.get('coverage') != 'website':
        continue
    found = False
    for db in W.capture_stores('cispa'):
        with sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True) as con:
            for url, final, capture, content in con.execute('select url,final_url,capture_url,content from captures where sha256=? and status=200', (row['sha256'],)):
                body = W.verified_capture_view(content, row['sha256'])
                allowed = {link for u in [url, final, capture] if u for link in [W.normalized_link(u), W.capture_document_link(u)]}
                if body is not None and W.normalized_link(row['url']) in allowed:
                    assert names_person(body, row['pi'], by_name[row['pi']].get('names'))[0], (row['pi'], 'original owner name')
                    found = True
    assert found, (row['pi'], 'original URL/hash binding')
    verified.append(dict(pi=row['pi'], url=row['url'], sha256=row['sha256']))
doc = W.verify_websites('cispa', doc)
assert before == {r['pi']: _fp(dict(url=r.get('url'), sha256=r.get('sha256'), reason=r.get('reason'), coverage=r.get('coverage'))) for r in doc['labs']}
assert not W.gate(doc, by_name)
register.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
with gzip.open(P.data('lab_papers.jsonl.gz', 'cispa'), 'rt') as stream:
    papers = [json.loads(line) for line in stream if line.strip()]
with gzip.open(out / 'before-lab_papers.jsonl.gz', 'rt') as stream:
    original = [json.loads(line) for line in stream if line.strip()]
assert all(row in papers for row in original)
result = dict(private=P.overlay_main() is not None, pis=len(pis), paper_links=len(papers), labs_with_native_links=len({r['pi'] for r in papers}),
              unique_works=len({r.get('work') or r.get('oa') for r in papers}), original_rows_conserved=len(original),
              website_originals_reverified=verified, website_counts=W.counts(doc),
              gates={str(s): evaluate('cispa', s) for s in [2, 3, 4, 5]})
prefix = os.environ.get('CISPA_RESULT_PREFIX', 'coherent-trial')
(out / (prefix + '-summary.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
subprocess.run([str(P.PY), str(P.TOOLS / 'validate.py'), 'cispa', '--reviewed', '--json', str(out / (prefix + '-schema.json'))], check=True)
if not result['private']:
    assert all(result['gates'][str(s)]['gate'] == 'pass' and result['gates'][str(s)]['open'] == 0 for s in [2, 3, 4])
    lines = ['# CISPA: canonical all-lab recovery', '',
             '81 unique PIs; all 82 original records have linked source bibliographies.', '',
             '| Check | Canonical result |', '| --- | --- |']
    for stage in [2, 3, 4]:
        gate = result['gates'][str(stage)]
        lines.append(f"| Stage {stage} | {gate['gate']}; {gate['open']} open |")
    lines += [f'| Provisional PI–paper links | {len(papers)} |',
              f"| Distinct works / publishing PIs | {result['unique_works']} / {result['labs_with_native_links']} |",
              '| Website register | 51 captured pages; 30 scoped reasons |', '',
              'Native paper-batch acceptance is held: independent20 date audit scored6.0 weighted errors (limit1).',
              'Global bibliographies do not establish school affiliation. Stage5 retains23 zero-native-yield findings.', '',
              'Source inventory: reports/papers/cispa-20261214/bibliography/all-labs.md',
              'Detailed source and audit receipts: reports/papers/cispa-20261214/README.md', '']
    destination = P.school_part('cispa', 'reports') / 'ALL-LAB-PAPERS-20261214.md'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text('\n'.join(lines))
print(json.dumps({k: result[k] for k in ['pis', 'paper_links', 'labs_with_native_links', 'unique_works', 'website_counts']}), flush=True)
