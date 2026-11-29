"""Apply the complete, source-verified Cambridge website decision batch."""
import collections
import copy
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path

import atlas_paths as P
import lab_websites as W
import stage_gate as G

base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
proposal = base / 'web-prep/consolidated-final-website-proposals.json'
raw = proposal.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'b24c8dfbe45633b865843a4a5c372128de40baaa17b753b6eedba9521c9b2334'
spec = json.loads(raw)
loader = importlib.util.spec_from_file_location('source_check', Path(__file__).parent.parent / 'purdue-vt-stage3-20261129/apply-site-repairs.py')
S = importlib.util.module_from_spec(loader)
loader.loader.exec_module(S)
path = P.reviewed_path('lab-websites.json', 'cambridge', code=Path.cwd())
baseline = base / 'baseline/lab-websites.json'
assert hashlib.sha256(baseline.read_bytes()).hexdigest() == 'b7c5f31e74f71a05413b493440007a454f0056d57c29d4b9fd3382f5faa32314'
doc = json.loads(baseline.read_text())
rows = {r['pi']: r for r in doc['labs']}
byname = {r['name']: r for r in G.pis_of('cambridge')}
assert len(byname) == 182
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
verified, used = {}, {}
bounded_scope = 'Recorded source and exact access outcome only; no global absence or empty-archive claim.'


def evidence(item):
    proof = item['proof']
    sha = proof['sha256']
    if sha not in verified:
        verified[sha] = S.source('cambridge', sha)
    page = verified[sha]
    for q in item['quotes']:
        assert ' '.join(q.split()) in page['text'], (proof['url'], q)
    return proof, page


def before(name):
    row = rows.setdefault(name, {'pi': name, 'checks': []})
    row['before_cambridge_stage3_website_repair'] = copy.deepcopy(row)
    row.update(retained_review=dict(reviewer='codex-cambridge-stage3-stage5-1129', reviewed_on='2026-11-29',
        why='Whole known-source class reviewed before native regeneration; preparation SHA256=' + hashlib.sha256(raw).hexdigest()), evidence_gaps=[])
    for k in ('review_note', 'rejected_url', 'rejected_reason', 'unverified_reason'):
        row.pop(k, None)
    return row


for item in spec['sites']:
    name = item['pi']
    assert name in byname and name not in used
    used[name] = 'site'
    row = before(name)
    proof, page = evidence(item['selected_evidence'])
    assert proof['exact_url_receipt']
    quotes = item['selected_evidence']['quotes']
    check = dict(source='web_search_reviewed', url=item['url'], at=now, source_fetched_at=proof['fetched_at'],
        sha256=proof['sha256'], name_quote=quotes[0], tie_quote=quotes[-1],
        result='primary_owned_page_and_school_tie_reviewed', reviewer='codex-cambridge-stage3-stage5-1129')
    assert W.official_check(check, item['url'])
    discovery = item.get('discovery_evidence')
    if discovery and 'proof' in discovery:
        evidence(discovery)
    elif discovery:
        parent_proof = discovery['source_proof']
        sha = parent_proof['sha256']
        if sha not in verified:
            verified[sha] = S.source('cambridge', sha)
        assert any(W.normalized_link(u) == W.normalized_link(discovery['url'])
                   for u, _, _ in W.literal_links(verified[sha]['body'], parent_proof['url'])), name
    kind = item['kind']
    scope = item.get('scope', bounded_scope)
    row.update(url=item['url'], sha256=proof['sha256'], kind=kind, status='found' if kind == 'lab_site' else 'none_found',
        coverage='website', reason_code='lab_site' if kind == 'lab_site' else 'pi_homepage_only_no_lab_site',
        reason='Captured named PI-owned ' + ('group/lab source. ' if kind == 'lab_site' else 'personal-homepage source. ') + scope,
        reason_scope=scope, verified=True, found_via='web_search_reviewed', official_link_status='recorded',
        official_link_evidence=[check], checks=list(row.get('checks') or []) + [check], checked_at=now,
        evidence=dict(url=item['url'], sha256=proof['sha256'], quote=quotes[0], quotes=quotes, observed=proof['fetched_at']),
        source_verification=proof, reviewed_discovery_evidence=discovery)
    row.pop('reason_type', None)
    # Selected-source provenance and child pointers cannot inherit another page.
    row.update(capture_provenance=dict(source_url=proof['url'], sha256=proof['sha256'],
        fetched_at=proof['fetched_at'], capture_url=proof.get('capture_url')),
        verification_quote=quotes[0], verification_reason=scope, verified_at=now,
        website_scope=scope, audited_at=now)
    for key in ('people_page', 'pubs_page', 'alumni_page', 'upstream_audit_reason', 'listed_on'):
        row.pop(key, None)
    if discovery and 'proof' in discovery:
        row['listed_on'] = discovery['proof']['url']
    elif discovery:
        row['listed_on'] = discovery['source_proof']['url']
    if name == 'Stylianos Kavadias':
        tie = 'Cambridge Judge Business School, University of Cambridge, Trumpington Street, Cambridge, CB2 1AG, UK'
        assert tie in page['text']
        check['tie_quote'] = tie
for item in spec['bounded_outcomes']:
    name = item['pi']
    assert name in byname and name not in used
    used[name] = 'bounded'
    row = before(name)
    assert row.get('coverage') != 'website', name
    code = item.get('reason_code') or item['proposed_reason_code']
    assert code in W.ABSENCE_REASONS
    proofs = []
    if item.get('source_evidence'):
        proof, page = evidence(item['source_evidence'])
        quotes = item['source_evidence']['quotes']
        proofs.append(dict(url=proof['url'], sha256=proof['sha256'], quote=quotes[0], observed=proof['fetched_at']))
        row.setdefault('checks', []).append(dict(source='reviewed_source_outcome', url=proof['url'], at=now,
            source_fetched_at=proof['fetched_at'], sha256=proof['sha256'], result=code, quote=quotes[0]))
    for primary in (byname[name].get('sources') or [])[:1]:
        row.setdefault('checks', []).append(dict(source='school_listing_or_appointment_review', url=primary['url'],
            at=now, sha256=primary.get('sha256'), result='named_appointment_source_reviewed_bounded_search'))
    for k in ('url', 'sha256', 'verified'):
        row.pop(k, None)
    row.update(status='none_found', coverage='reason', reason_code=code, reason=item.get('reason') or item['why'],
        reason_scope=item.get('scope', bounded_scope), reason_type='access_blocked' if code == 'host_access_blocked' else
        'other_institution' if code == 'site_at_other_institution' else 'search_no_eligible_site',
        checked_at=now, reviewed_outcome_sources=proofs)
for item in spec['retained_positive_scope_corrections']:
    name = item['pi']
    assert name in byname and name not in used
    used[name] = 'scope'
    row = before(name)
    assert row['url'] == item['keep_selected_url'] and row['sha256'] == item['keep_selected_sha256'] and row['coverage'] == 'website', name
    if row['sha256'] not in verified:
        verified[row['sha256']] = S.source('cambridge', row['sha256'])
    row.update(reason='Retained named personal homepage within its dated source scope. ' + item['scope_correction'],
        reason_scope=item['scope_correction'], reading_limit=item['scope_correction'],
        related_source_targets=item.get('related_targets', []), stage6_requires_separate_scope_review=True)
    if item.get('additional_proof'):
        row['additional_scope_proof'] = item['additional_proof']
for item in spec['exact_access_outcomes']:
    receipt = item['receipt']
    check = dict(source='candidate_site_review', url=receipt['url'], at=receipt['at'],
        result=receipt.get('error') or 'HTTP ' + str(receipt.get('status')), status=receipt.get('status'),
        scope=item.get('scope', bounded_scope))
    if receipt.get('person') in rows:
        rows[receipt['person']].setdefault('checks', []).append(check)
ids = json.loads(P.data('identity-bindings-school.json', 'cambridge').read_text())
newnames = [r['name'] for r in json.loads((base / 'expanded-pis.json').read_text())]
for name in newnames:
    row, binding = rows[name], ids[name]
    ev = binding['identity_evidence'][0]
    row.setdefault('checks', []).append(dict(source='dblp_dump', url=binding['dblp'][0], at=now, sha256=ev['sha256'],
        result='original_official_dump_person_and_homepage_urls_read', dump=P.DBLP_DUMP_FILE))
    for orcid in binding['orcid']:
        row['checks'].append(dict(source='orcid', url='https://orcid.org/' + orcid, at=now,
            result='literal_own_identifier_from_dump; researcher-url_endpoint_not_contacted_under_host_policy'))
    if not binding['orcid']:
        row['checks'].append(dict(source='orcid', url=binding['dblp'][0], at=now,
            result='no_own_ORCID_in_selected_dump_person; no_identifier_invented'))
    assert name in used
assert set(rows) == set(byname) and len(rows) == 182
oldorder = [r['pi'] for r in doc['labs']]
order = oldorder + [n for n in newnames if n not in oldorder]
doc.update(labs=[rows[n] for n in order], pi_keys=sorted(rows), stage3_source_repaired_at=now,
    reviewed_source_population=182, stage3_source_preparation_sha256=hashlib.sha256(raw).hexdigest(),
    stage3_exact_access_outcomes=spec['exact_access_outcomes'], stage3_superseded_preparation=spec['initial_superseded'])
doc['counts'] = W.counts(doc)
doc['reason_type_counts'] = dict(collections.Counter(r.get('reason_type') for r in doc['labs'] if r.get('reason_type')))
path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
receipt = dict(school='cambridge', target=str(path), proposal_sha256=hashlib.sha256(raw).hexdigest(),
    source_hashes_verified=len(verified), cases=used, rows=len(rows), new_pi_rows=newnames,
    register_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
(base / 'website-repair-application.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
print('Applied15owned sites,14bounded outcomes,8scope corrections;14new records;182totalsource outcomes.')
