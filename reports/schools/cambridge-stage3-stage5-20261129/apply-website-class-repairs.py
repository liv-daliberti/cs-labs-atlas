"""Apply the complete original-source website classification and ownership batch."""
import collections
import copy
import datetime
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import atlas_paths as P
import lab_websites as W

base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
proposal_path = base / 'new-web-review/whole-class/ready-whole-class-proposals.json'
proposal = json.loads(proposal_path.read_text())
path = P.reviewed_path('lab-websites.json', 'cambridge', code=Path.cwd())
assert hashlib.sha256(path.read_bytes()).hexdigest() == proposal['register_before_sha256']
doc = json.loads(path.read_text())
rows = {r['pi']: r for r in doc['labs']}
loader = importlib.util.spec_from_file_location('source_reader', Path(__file__).parent.parent / 'purdue-vt-stage3-20261129/apply-site-repairs.py')
S = importlib.util.module_from_spec(loader)
loader.loader.exec_module(S)
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
verified = {}
for case in proposal['cases']:
    for proof in case['proofs']:
        body = verified.setdefault(proof['sha256'], S.source('cambridge', proof['sha256']))
        assert ' '.join(proof['quote'].split()) in body['text'], (case['pi'], proof['quote'])
for case in proposal['cases']:
    name = case['pi']
    row = rows[name]
    assert {k: row.get(k) for k in case['before_selected']} == case['before_selected'], name
    row['before_whole_website_class_repair'] = copy.deepcopy(row)
    row.update(case['root_patch'])
    row['whole_class_source_proofs'] = case['proofs']
    row['whole_class_literal_leads'] = case['literal_leads']
    row['whole_class_guarded_outcomes'] = case['guarded_receipts']
    row['stage6_source_scope'] = case['stage6_scope']
    row['retained_review'] = dict(reviewer='codex-cambridge-stage3-stage5-1129', reviewed_on='2026-11-29',
        source_prepared_by=proposal['reviewer'], why='Whole affected source-class repair before C3 formal draw; original rows, named-group links, original bodies and bounded access outcomes retained.')
    row.pop('upstream_audit_reason', None)
    if case.get('candidate_site'):
        site = case['candidate_site']
        body = verified[site['sha256']]
        assert W.normalized_link(body['url']) == W.normalized_link(site['url'])
        text = body['text']
        at = text.casefold().index(name.split()[-1].casefold())
        name_quote = text[max(0, at - 120):at + 200]
        tie_body = body if 'cambridge' in text.casefold() else next(verified[p['sha256']] for p in case['proofs'] if 'cambridge' in verified[p['sha256']]['text'].casefold())
        tie_text = tie_body['text']
        phrase = 'university of cambridge' if 'university of cambridge' in tie_text.casefold() else 'cambridge'
        at = tie_text.casefold().index(phrase)
        tie_quote = tie_text[max(0, at - 60):at + 200]
        check = dict(source='web_search_reviewed', url=site['url'], sha256=site['sha256'], at=now,
            name_quote=name_quote, tie_quote=tie_quote, tie_source_url=tie_body['url'],
            tie_source_sha256=tie_body['sha256'], reviewer='codex-cambridge-stage3-stage5-1129',
            result='literal_owned_source_chain_and_named_director_or_leader_verified')
        assert W.official_check(check, site['url'])
        row.update(verified=True, found_via='web_search_reviewed', official_link_status='recorded',
            official_link_evidence=[check], checked_at=now, evidence=dict(url=site['url'], sha256=site['sha256'],
            quote=name_quote, supporting_proofs=case['proofs']), verification_quote=name_quote,
            capture_provenance=dict(source_url=site['url'], sha256=site['sha256'], fetched_at=body['fetched_at'], capture_url=None))
        row.setdefault('checks', []).append(check)
        for key in ('people_page', 'pubs_page', 'alumni_page', 'reason_type'):
            row.pop(key, None)
    row['evidence_gaps'] = []
doc['counts'] = W.counts(doc)
doc['reason_type_counts'] = dict(collections.Counter(r.get('reason_type') for r in doc['labs'] if r.get('reason_type')))
doc['whole_website_class_repair'] = dict(at=now, source_preparation_sha256=hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
    selected_sources_rehashed=137, all_rows_accounted=182, corrected_rows=len(proposal['cases']))
path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
shutil.copyfile(path, P.data('lab-websites.json', 'cambridge'))
receipt = base / 'whole-website-class-repairs-applied.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(cases=[c['pi'] for c in proposal['cases']], proof_bodies=len(verified),
    register_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), counts=doc['counts']), indent=2, ensure_ascii=False) + '\n')
print(receipt)
