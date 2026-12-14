"""Verify actual native identities, original site evidence and source conservation."""
import gzip
import hashlib
import json
import os
import sqlite3
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import atlas_paths as P
import lab_websites as W
from person_fetch import names_person
from stage_audit import _fp
from stage_gate import evaluate

out = Path(os.environ['MBZUAI_REPORT'])
pis = json.loads(P.data('pis.json', 'mbzuai').read_text())
original_pis = json.loads((out / 'before-pis.json').read_text())
assert len(pis) == 109 and {p['pi'] for p in pis} == {p['pi'] for p in original_pis}
bindings = json.loads(P.data('identity-bindings-school.json', 'mbzuai').read_text())
by_name = {p['pi']: p for p in pis}
for pi in pis:
    assert set(pi.get('dblp', [])) <= set(bindings[pi['pi']]['dblp']), (pi['pi'], 'unexpected global DBLP expansion')
    assert set(pi.get('orcid', [])) <= set(bindings[pi['pi']]['orcid']), (pi['pi'], 'unexpected ORCID inheritance')


def capture(url, sha):
    found = []
    for db in W.capture_stores('mbzuai'):
        with sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True) as con:
            for original, final, archived, content in con.execute('select url,final_url,capture_url,content from captures where sha256=? and status=200', (sha,)):
                body = W.verified_capture_view(content, sha)
                links = {link for u in [original, final, archived] if u for link in [W.normalized_link(u), W.capture_document_link(u)]}
                if body is not None and W.normalized_link(url) in links:
                    found.append(body)
    assert found, (url, sha, 'no hash-valid original URL binding')
    return found[0]


register = P.data('lab-websites.json', 'mbzuai')
doc = json.loads(register.read_text())
before = {r['pi']: _fp(dict(url=r.get('url'), sha256=r.get('sha256'), reason=r.get('reason'), coverage=r.get('coverage'))) for r in doc['labs']}
verified = []
for row in doc['labs']:
    if row.get('coverage') != 'website':
        continue
    body = capture(row['url'], row['sha256'])
    aliases = by_name[row['pi']].get('names', []) + bindings[row['pi']].get('aliases', [])
    rendered = row.get('rendered_source_review')
    if rendered:
        assert row['pi'] == 'Mohammad Yaqub'
        assert rendered['method'] == 'captured_http_first_party_module_and_offline_firefox_public_UI'
        facts = Path(rendered['source_facts_path'])
        assert hashlib.sha256(facts.read_bytes()).hexdigest() == rendered['source_facts_sha256']
        for source in rendered['http_originals']:
            capture(source['url'], source['sha256'])
        owner = rendered['owner_source']
        module = capture(owner['url'], owner['sha256'])
        assert owner['quote'].encode() in module and b'Mohamed bin Zayed University of Artificial Intelligence' in module
        assert urlsplit(owner['url']).path.encode() in body
        team = next(d for d in rendered['derived_documents'] if d['public_url'].endswith('/team'))
        dom, visible = Path(team['dom_path']), Path(team['visible_path'])
        assert hashlib.sha256(dom.read_bytes()).hexdigest() == team['dom_sha256']
        assert hashlib.sha256(visible.read_bytes()).hexdigest() == team['visible_sha256']
        assert names_person(dom.read_bytes(), row['pi'], aliases)[0]
        assert 'Mohamed bin Zayed University of Artificial Intelligence' in BeautifulSoup(dom.read_bytes(), 'html.parser').get_text(' ', strip=True)
        row.pop('reason_type', None)  # the prior pending decision remains in source history
        row.pop('pending_url', None)
        method = 'original HTTP/resource graph plus separately hashed actual public UI'
    elif row['pi'] == 'Chaoyang Song':
        # The owned page states the full name in family-name-first order.
        # Its own literal ORCID link bridges that order to the independently
        # reviewed identity; this grants no global name-only binding.
        assert row['sha256'] == 'b65f8a56f0819376738f1e3115e5dd441695ae249cafcaa4c95eca8545c33978'
        assert W.normalized_link(row['url']) == W.normalized_link('https://bionicdl.ancorasir.com/')
        soup = BeautifulSoup(body, 'html.parser')
        assert 'led by Prof. Song Chaoyang' in soup.get_text(' ', strip=True)
        assert names_person(body, 'Song Chaoyang')[0]
        orcid = '0000-0002-0166-8112'
        assert orcid in {o.rstrip('/').rsplit('/', 1)[-1] for o in bindings[row['pi']]['orcid']}
        assert any(a['href'].rstrip('/') == 'https://orcid.org/' + orcid and orcid in a.get_text(' ', strip=True)
                   for a in soup.find_all('a', href=True))
        method = 'named original HTTP body: source-stated Song Chaoyang order with exact reviewed own ORCID href'
    else:
        assert names_person(body, row['pi'], aliases)[0], (row['pi'], 'named original owner')
        method = 'named original HTTP body'
    verified.append(dict(pi=row['pi'], url=row['url'], sha256=row['sha256'], verification_method=method))
doc = W.verify_websites('mbzuai', doc)
assert before == {r['pi']: _fp(dict(url=r.get('url'), sha256=r.get('sha256'), reason=r.get('reason'), coverage=r.get('coverage'))) for r in doc['labs']}
assert not W.gate(doc, by_name), W.gate(doc, by_name)
register.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
with gzip.open(P.data('lab_papers.jsonl.gz', 'mbzuai'), 'rt') as stream:
    papers = [json.loads(line) for line in stream if line.strip()]
with gzip.open(out / 'before-lab_papers.jsonl.gz', 'rt') as stream:
    original_papers = [json.loads(line) for line in stream if line.strip()]
assert all(row in papers for row in original_papers)
students_before = json.loads((out / 'before-students.json').read_text())
students_now = json.loads(P.data('students.json', 'mbzuai').read_text())
assert all(row in students_now.get(pi, []) for pi, rows in students_before.items() for row in rows)
result = dict(private=P.overlay_main() is not None, pis=len(pis), paper_links=len(papers), unique_works=len({r.get('work') or r.get('oa') for r in papers}),
              labs_with_native_links=len({r['pi'] for r in papers}), original_rows_conserved=len(original_papers),
              website_originals_reverified=verified, website_counts=W.counts(doc), gates={str(s): evaluate('mbzuai', s) for s in [2, 3, 4, 5]})
canonical_rows = sorted(json.dumps(r, sort_keys=True, separators=(',', ':'), ensure_ascii=False) for r in papers)
result['paper_population_sha256'] = hashlib.sha256(('\n'.join(canonical_rows) + '\n').encode()).hexdigest()
result['paper_population_normalization'] = 'Full canonical JSON rows; compact separators; lexical row order; UTF8 LF including final LF; nested list order preserved.'
audit_manifest = out.parent.parent / 'mbzuai-independent-dates-20261214/paper-audit-r1/freeze-manifest.json'
if audit_manifest.exists():
    assert result['paper_population_sha256'] == json.loads(audit_manifest.read_text())['full_population_sha256'], 'Independent paper-audit population changed.'
if not result['private']:
    frozen_private = json.loads((out / 'coherent-trial-summary.json').read_text())
    assert result['paper_population_sha256'] == frozen_private['paper_population_sha256'], 'Canonical rebuild must conserve the complete frozen private paper population.'
prefix = os.environ.get('MBZUAI_RESULT_PREFIX', 'coherent-trial')
(out / (prefix + '-summary.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
subprocess.run([str(P.PY), str(P.TOOLS / 'validate.py'), 'mbzuai', '--reviewed', '--json', str(out / (prefix + '-schema.json'))], check=True)
if not result['private'] or os.environ.get('MBZUAI_REQUIRE_TARGET_GATES') == '1':
    assert all(result['gates'][str(s)]['gate'] == 'pass' and result['gates'][str(s)]['open'] == 0 for s in [2, 3, 4])
if not result['private']:
    acceptance_path = P.data('labpage-acceptance.json', 'mbzuai')
    acceptance = json.loads(acceptance_path.read_text()) if acceptance_path.exists() else {}
    paper_review = acceptance.get('papers') or {}
    lines = ['# MBZUAI: canonical all-lab recovery', '',
             'All 109 original PI labs have a linked source-bibliography page.', '',
             '| Check | Canonical result |', '| --- | --- |']
    for stage in [2, 3, 4]:
        gate = result['gates'][str(stage)]
        lines.append(f"| Stage {stage} | {gate['gate']}; {gate['open']} open |")
    lines += [f'| Provisional PI–paper links | {len(papers)} |',
              f"| Distinct works / publishing PIs | {result['unique_works']} / {result['labs_with_native_links']} |",
              f"| Website register | {len(verified)} captured websites; {len(doc['labs']) - len(verified)} scoped reasons |", '',
              'Native paper-batch acceptance: ' + ('accepted by recorded independent audit.' if paper_review.get('accepted') else 'held; see the independent paper audit and recorded acceptance decision.'),
              paper_review.get('reason') or '',
              'Global author bibliographies do not establish school affiliation or appointment years.', '',
              'Source inventory: reports/papers/mbzuai-20261214/bibliography/all-labs.md',
              'Source and audit receipts: reports/papers/mbzuai-20261214/README.md', '']
    destination = P.school_part('mbzuai', 'reports') / 'ALL-LAB-PAPERS-20261214.md'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text('\n'.join(lines))
print(json.dumps({k: result[k] for k in ['private', 'pis', 'paper_links', 'unique_works', 'labs_with_native_links', 'website_counts']}), flush=True)
