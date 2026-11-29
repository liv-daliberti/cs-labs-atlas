"""Apply the independent final source-preparation findings before formal review."""
import collections
import copy
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path

import atlas_paths as P
import lab_websites as W

base = P.SCRATCH / 'cambridge-stage3-stage5-20261129'
loader = importlib.util.spec_from_file_location('source_reader', Path(__file__).parent.parent / 'purdue-vt-stage3-20261129/apply-site-repairs.py')
S = importlib.util.module_from_spec(loader)
loader.loader.exec_module(S)
path = P.reviewed_path('lab-websites.json', 'cambridge', code=Path.cwd())
doc = json.loads(path.read_text())
rows = {r['pi']: r for r in doc['labs']}
proposal_path = base / 'home-prep/website-source-precheck/root-apply-proposals.json'
proposals = json.loads(proposal_path.read_text())
policy_path = base / 'web-prep/fetch-04/fetched-cambridge.jsonl'
policy = [json.loads(line) for line in policy_path.read_text().splitlines()]
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
applied = []
for case in proposals['cases']:
    name, pages = case['pi'], []
    row = rows[name]
    row['before_final_source_precheck_correction'] = copy.deepcopy(row)
    for ev in case['evidence']:
        body = S.source('cambridge', ev['sha256'])
        assert ' '.join(ev['quote'].split()) in body['text'], name
        pages.append(body)
    if name == 'Eiko Yoneki':
        row.update(case['root_apply'])
        row.update(verification_reason=row['reason'], website_scope=row['reason'])
        row.pop('upstream_audit_reason', None)
    elif 'literal_target' in case:
        hit = next(r for r in policy if r['url'] == case['literal_target'])
        assert hit['error'] == 'wayback-only-host' and not hit.get('sha256')
        ev = case['evidence'][0]
        row.update(status='none_found', coverage='reason', reason_code='host_access_blocked', reason_type='access_blocked',
            reason='The readable named Mathematics profile literally links ' + case['literal_target'] +
                   '. The exact guarded check returned wayback-only-host at ' + hit['at'] +
                   '. The target body was not read under the collection policy; no absence of a homepage or archived capture is inferred.',
            reason_scope='Exact named source and target-policy outcome only.', linked_site_candidates=[case['literal_target']],
            reviewed_outcome_sources=case['evidence'], checked_at=now)
        row.setdefault('checks', []).extend([dict(source='school_profile_link', url=case['literal_target'], on=ev['url'],
            at=now, sha256=ev['sha256'], quote=ev['quote'], result='listed'),
            dict(source='candidate_site_review', url=hit['url'], at=hit['at'], result=hit['error'], status=hit.get('status'),
                 receipt_path=str(policy_path), receipt_sha256=hashlib.sha256(policy_path.read_bytes()).hexdigest())])
        row.pop('url', None)
        row.pop('sha256', None)
        row.pop('upstream_audit_reason', None)
    else:
        assert name == 'Xiaoxiang Na'
        site, body = case['candidate_site'], pages[-1]
        quotes = [e['quote'] for e in case['evidence']]
        tie_page = body if 'cambridge' in body['text'].casefold() else pages[0]
        at = tie_page['text'].casefold().index('cambridge')
        tie = tie_page['text'][max(0, at - 80):at + 220]
        check = dict(source='web_search_reviewed', url=site['url'], at=now, sha256=site['sha256'],
            name_quote=quotes[-1], tie_quote=tie, tie_source_url=tie_page['url'], tie_source_sha256=tie_page['sha256'],
            reviewer='codex-cambridge-stage3-stage5-1129', result='named_lead_investigator_and_Cambridge_tie_reviewed')
        assert W.official_check(check, site['url'])
        row.update(url=site['url'], sha256=site['sha256'], kind='lab_site', status='found', coverage='website', reason_code='lab_site',
            reason='Captured shared centre research source for the named lead investigator. ' + site['scope'],
            reason_scope=site['scope'], website_scope=site['scope'], verified=True, found_via='web_search_reviewed',
            official_link_status='recorded', official_link_evidence=[check], checked_at=now,
            evidence=dict(url=site['url'], sha256=site['sha256'], quote=quotes[-1], supporting_proofs=case['evidence']),
            capture_provenance=dict(source_url=site['url'], sha256=site['sha256'], fetched_at=body['fetched_at'], capture_url=None),
            verification_quote=quotes[-1], verification_reason=site['scope'], source_readiness_proofs=case['evidence'])
        row.setdefault('checks', []).append(check)
        for key in ('reason_type', 'people_page', 'pubs_page', 'alumni_page', 'upstream_audit_reason'):
            row.pop(key, None)
    row['retained_review'] = dict(reviewer='codex-cambridge-stage3-stage5-1129', reviewed_on='2026-11-29',
        why='Independent whole changed-record source precheck corrected before the first formal draw; exact history and source evidence preserved.')
    row['evidence_gaps'] = []
    applied.append(name)
doc['counts'] = W.counts(doc)
doc['reason_type_counts'] = dict(collections.Counter(r.get('reason_type') for r in doc['labs'] if r.get('reason_type')))
doc['final_source_readiness_corrections'] = dict(at=now, cases=applied, policy_receipts=policy)
path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
(base / 'website-final-precheck-application.json').write_text(json.dumps(dict(cases=applied,
    register_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source_precheck_sha256=hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
    policy_receipts=policy), indent=2) + '\n')
co_path = P.reviewed_path('census-overrides-school.json', 'cambridge', code=Path.cwd())
co = json.loads(co_path.read_text())
r = co['Mike Gordon']
assert r.get('no_papers')
r['before_20261129_scoped_paper_search'] = dict(no_papers=r['no_papers'], why_no_papers=r['why_no_papers'])
r['why_no_papers'] = ('2026-11-29 source-bounded attribution review: selected official DBLP person g/MichaelJCGordon has46publications, '
    'latest2012, and no2016–2026 record. Full1131-page/225142-work saved school sweep was checked with explicit broad Michael/Mike/M.-initial '
    'predicates;42candidate authorships were individually reviewed. None positively binds this actor. Four unbound provider claims and '
    'the owned Articles/2016-retirement child links are retained as leads, including collection access limits. No currently attributable '
    'in-window research publication is established; this is not a global publication-absence claim and is not inferred from death.')
report = base / 'identity-prep-review/gordon-source-prep.json'
r['paper_search_review'] = dict(reviewed_by='codex-cambridge-stage3-stage5-1129', reviewed_on='2026-11-29', receipt=str(report),
    receipt_sha256=hashlib.sha256(report.read_bytes()).hexdigest(), unbound_claims_retained=4)
co_path.write_text(json.dumps(co, indent=1, ensure_ascii=False) + '\n')
print('Applied4websiteprecheckcorrections and source-scoped Gordon paper-hold rationale.')
