"""Review actual captured SPA resources plus separately retained public UI.

The HTTP shell retains its transport hash. A rendered DOM never masquerades as
an HTTP response; the existing explicit source hand-review path records the
owner/school conclusion from the complete, reproducibly captured source graph.
"""
import hashlib
import json
import os
import sqlite3
from pathlib import Path

import atlas_paths as P
import lab_websites as W

out = Path(os.environ['MBZUAI_REPORT'])
packet = out.parent.parent / 'mbzuai-independent-20261214/yaqub-source-batch/sealed'
facts_path = packet / 'yaqub-primary-source-facts.json'
assert hashlib.sha256(facts_path.read_bytes()).hexdigest() == 'df312757d47a877ae3d90670bbe4695b8309a21407f238b191bb1f09d392f107'
assert hashlib.sha256((packet / 'MANIFEST.json').read_bytes()).hexdigest() == '23bc960d3d5c53880f150da1ced93e23ce297cdd7bcd4e76e2db0fcf02699e8b'
facts = json.loads(facts_path.read_text())
selected_url = 'https://mbzuai-biomedia.com/'
root = next(s for s in facts['actual_http_originals'] if s['url'] == selected_url)
module = next(s for s in facts['actual_http_originals'] if s['url'].endswith('.js'))
assert root['sha256'] == '022ecef9070fea0fe713f9861f78062fafdd02d9959d8c40cddffbae65b254dd'
assert module['sha256'] == 'bb7a9ba31e37e8baab37d77af59472ee2e706046a7cf4f082940a2061ecbdcf6'
for source in facts['actual_http_originals']:
    raw = (packet / 'originals' / source['raw_filename']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == source['sha256']
module_body = (packet / 'originals' / module['raw_filename']).read_bytes()
assert b'Mohammad Yaqub' in module_body and b'Mohamed bin Zayed University of Artificial Intelligence' in module_body
root_body = (packet / 'originals' / root['raw_filename']).read_bytes()
assert module['url'].split('mbzuai-biomedia.com', 1)[1].encode() in root_body
derived = []
for route in ['root', 'team', 'about']:
    public_url = selected_url if route == 'root' else selected_url + route
    receipt = next(r for r in facts['derived_public_ui_observations'] if r['original_public_url'] == public_url)
    dom = packet / (route + '.derived-dom.html')
    visible = packet / (route + '.derived-visible.txt')
    assert hashlib.sha256(dom.read_bytes()).hexdigest() == receipt['derived_dom_sha256']
    assert hashlib.sha256(visible.read_bytes()).hexdigest() == receipt['derived_visible_sha256']
    derived.append(dict(public_url=public_url, dom_path=str(dom), dom_sha256=receipt['derived_dom_sha256'],
                        visible_path=str(visible), visible_sha256=receipt['derived_visible_sha256'],
                        source_kind='derived offline Firefox public UI; not HTTP bytes'))
team = (packet / 'team.derived-visible.txt').read_text()
assert 'Dr. Mohammad Yaqub' in team and facts['source_kind_observations']['school_role_quote'] in team

private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
destination = P.data_w('labpage-audit-captures.sqlite', 'mbzuai')
assert destination.resolve().is_relative_to(private)
with sqlite3.connect((packet / 'captures-mbzuai.sqlite').as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
    src.row_factory = sqlite3.Row
    columns = [r[1] for r in dst.execute('pragma table_info(captures)') if not r[5]]
    source_columns = {r[1] for r in src.execute('pragma table_info(captures)')}
    columns = [c for c in columns if c in source_columns]
    for row in src.execute('select * from captures'):
        if row['status'] == 200 and row['content'] is not None:
            assert W.verified_capture_view(row['content'], row['sha256']) is not None
        if dst.execute('select 1 from captures where url=? and sha256=? and fetched_at=?',
                       (row['url'], row['sha256'], row['fetched_at'])).fetchone():
            continue
        dst.execute('insert into captures (' + ','.join(columns) + ') values (' + ','.join('?' for _ in columns) + ')', [row[c] for c in columns])
    dst.commit()

doc = json.loads(P.data('lab-websites.json', 'mbzuai').read_text())
row = next(r for r in doc['labs'] if r['pi'] == 'Mohammad Yaqub')
row.setdefault('upstream_source_history', []).append({k: v for k, v in row.items() if k != 'upstream_source_history'})
for field in ['retained_review', 'review_note', 'unverified_reason', 'rejected_url', 'access_evidence',
              'reason_type', 'pending_url', 'people_page', 'pubs_page', 'alumni_page']:
    row.pop(field, None)
proof = facts['official_source_link_proof']
official = dict(source='school_profile_link', on=proof['url'], url=selected_url,
                at='2023-07-03', source_sha256=proof['sha256'], href=proof['literal_link']['href'],
                anchor=proof['literal_link']['text'], result='listed')
reason = ('Actual HTTP shell and literal first-party module were replayed offline in standard Firefox. '
          'The resulting public root/team/about UI explicitly names Mohammad Yaqub as Group Lead and MBZUAI Associate Professor. '
          'HTTP, module, derived DOM and visible text retain distinct source hashes; no rendered text is labeled an HTTP original.')
kind_review = dict(sha256=root['sha256'], reviewer='codex-mbzuai-1214',
                   note='Actual own named roster in source-graph-backed public UI; lists members: True; group heading: Biomedical Image Analysis Group',
                   qualification='Client-rendered page: explicit captured-source-graph hand review; original HTTP is a shell.')
row.update(coverage='website', url=selected_url, sha256=root['sha256'], kind='lab_site', reason_code='lab_site',
           status='found', reason='Captured and explicitly source-reviewed BioMedIA group website.',
           found_via='school_profile_link', listed_on=proof['url'], official_link_status='recorded', official_link_evidence=[official],
           evidence=dict(url=selected_url, sha256=root['sha256'], quote='BioMedIA', quote_kind='literal HTTP title; owner evidence is separate'),
           rendered_source_review=dict(method='captured_http_first_party_module_and_offline_firefox_public_UI',
                                       source_facts_path=str(facts_path), source_facts_sha256=hashlib.sha256(facts_path.read_bytes()).hexdigest(),
                                       http_originals=[dict(url=s['url'], sha256=s['sha256']) for s in facts['actual_http_originals']],
                                       owner_source=dict(url=module['url'], sha256=module['sha256'], quote='Mohammad Yaqub', quote_kind='literal JavaScript string'),
                                       derived_documents=derived, why=reason),
           reviewed_kind=kind_review, papers_page_status='pending_review', students_page_status='pending_review',
           checks=[official, dict(source='candidate_site', url=selected_url, at=root['fetched_at'], result='http_200_client_rendered_shell', sha256=root['sha256'])])
reviews = json.loads(P.data('person-website-review.json', 'mbzuai').read_text())
reviews['rows'] = [r for r in reviews['rows'] if r.get('person') != 'Mohammad Yaqub']
reviews['rows'].append(dict(person='Mohammad Yaqub', url=selected_url, sha256=root['sha256'], decision='verified',
                            reviewer='codex-mbzuai-1214', reviewed_on='2026-12-14', reason=reason,
                            kind_review=kind_review, rendered_source_review=row['rendered_source_review']))
P.data_w('person-website-review.json', 'mbzuai').write_text(json.dumps(reviews, ensure_ascii=False, indent=2) + '\n')
doc = W.verify_websites('mbzuai', doc)
assert next(r for r in doc['labs'] if r['pi'] == 'Mohammad Yaqub')['verified']
P.data_w('lab-websites.json', 'mbzuai').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
(out / 'rendered-source-candidate-summary.json').write_text(json.dumps(dict(counts=W.counts(doc), problems=W.gate(doc, [r['pi'] for r in doc['labs']])), indent=2) + '\n')
print(json.dumps(dict(counts=W.counts(doc), problems=W.gate(doc, [r['pi'] for r in doc['labs']]))))
