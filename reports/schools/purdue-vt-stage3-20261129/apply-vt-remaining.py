"""Verify and apply the independent remaining-board source proposals; leave pending fetches untouched."""
import hashlib
import importlib.util
import json
import sqlite3
import subprocess
import sys
import zlib
from pathlib import Path

import atlas_paths as P
import lab_websites as W

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('source_repairs', HERE / 'apply-site-repairs.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def check_policy(evidence):
    path = Path(evidence['store'])
    con = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    row = (con.execute('select * from captures where id=?', (evidence['id'],)).fetchone() if 'id' in evidence else
           con.execute('select * from captures where url=? and sha256=? and fetched_at=?',
                       (evidence['url'], evidence['sha256'], evidence['fetched_at'])).fetchone())
    con.close()
    assert row is not None
    row = dict(row)
    for key in ('url', 'status', 'sha256', 'fetched_at', 'error'):
        if key in evidence:
            assert row[key] == evidence[key], (key, evidence['url'])
    if row['sha256'] and row['content']:
        body = zlib.decompress(row['content'])
        assert hashlib.sha256(body).hexdigest() == row['sha256']
    return {k: row[k] for k in ('url', 'status', 'sha256', 'fetched_at', 'error')}


def main():
    report = json.loads((HERE / 'vt-review/remaining-board-proposals.json').read_text())
    fixes = dict(sites=[], linked_sites=[], bounded_outcomes=[])
    access = []
    for case in report['cases']:
        action = case['proposed_action']
        if action.startswith(('resolve_', 'read_untried_', 'read_exact_')):
            continue
        if action in ('record_bounded_access_outcome_with_exact_policy_receipt',
                      'replace_shared_center_root_with_bounded_linked_personal_site_access_outcome',
                      'record_bounded_access_outcome_at_actual_redirect_destination'):
            access.append(case)
            continue
        evidence = case['evidence']
        for e in evidence:
            src = e.get('source') or e.get('official_profile')
            if not src:
                if e.get('status') is not None and e.get('store'):
                    check_policy(e)
                continue
            page = R.source('vt', src['sha256'])
            for q in e.get('literal_quotes', []):
                assert ' '.join(q.split()) in page['text'], (case['pi'], q)
        if action == 'select_verified_owned_vt_page':
            own = evidence[0]
            quotes = own['literal_quotes']
            fixes['sites'].append(dict(pi=case['pi'], url=case['selected_url'], sha256=case['selected_sha256'],
                name_quote=quotes[0], tie_quote=quotes[-1], why=case['explanation'],
                kind='lab_site' if case['pi'] == 'J. Todd Ogle' else 'pi_homepage'))
        elif action == 'retain_named_officially_linked_site_with_reading_limit':
            if case['pi'] == 'David H Smith IV.':
                continue  # the guarded rendered body is handled using its separate original/DOM receipts
            own = evidence[0]
            profile = evidence[1]['official_profile']
            fixes['linked_sites'].append(dict(pi=case['pi'], url=own['source']['url'], sha256=own['source']['sha256'],
                name_quote=own['literal_quotes'][0], profile_url=profile['url'], profile_sha256=profile['sha256'],
                why=case['explanation'], reading_limit=case['explanation']))
        else:
            sources = []
            for e in evidence:
                if 'source' not in e:
                    continue
                src = e['source']
                for q in e.get('literal_quotes') or [None]:
                    sources.append(dict(url=src['url'], sha256=src['sha256'], quote=q))
            fixes['bounded_outcomes'].append(dict(pi=case['pi'], sources=sources,
                reason_code=case.get('proposed_reason_code', 'profile_only_no_homepage'), why=case['explanation']))
    output = HERE / 'vt-remaining-repair-spec.json'
    output.write_text(json.dumps(fixes, indent=1, ensure_ascii=False) + '\n')
    subprocess.run([sys.executable, str(HERE / 'apply-site-repairs.py'), 'vt', str(output)], check=True)
    target = P.reviewed_path('lab-websites.json', 'vt', code=Path.cwd())
    doc = json.loads(target.read_text())
    rows = {r['pi']: r for r in doc['labs']}
    for case in access:
        # Preserve the actual robots/error record, not the fetcher's overbroad "Disallow" label.
        receipts = [check_policy(e) for e in case['evidence'] if 'id' in e]
        assert receipts, case['pi']
        checks = []
        for lead in case.get('literal_official_leads', []):
            src = lead.get('source')
            if src:
                page = R.source('vt', src['sha256'])
                source_url = src['url']
                sha = src['sha256']
            else:
                source_url = lead['source_url']
                hit = W.stored_captures('vt', {source_url}).get(source_url)
                assert hit is not None, (case['pi'], source_url)
                sha = hit[0]
                page = R.source('vt', sha)
            assert any(W.normalized_link(u) == W.normalized_link(lead['url'])
                       for u, _label, _href in W.literal_links(page['body'], source_url)), (case['pi'], lead['url'])
            checks.append(dict(source='school_profile_link', url=lead['url'], on=source_url,
                               at=page['fetched_at'], sha256=sha, result='listed'))
        row = rows[case['pi']]
        R.remember(row, case['explanation'])
        row.pop('url', None)
        row.pop('sha256', None)
        row.update(status='none_found', coverage='reason', reason_code='host_access_blocked', reason_type='access_blocked',
                   reason=case['explanation'] + ' Observed source-policy outcomes: ' +
                       '; '.join(f"{e['url']} HTTP={e['status']} error={e['error']} at {e['fetched_at']}" for e in receipts),
                   reason_scope='Specified captured source/policy outcomes only; no global website absence, literal Disallow, or archive-absence inference.',
                   policy_source_receipts=receipts, linked_site_candidates=[x['url'] for x in case.get('literal_official_leads', [])],
                   checks=list(row.get('checks') or []) + checks + [dict(source='source_policy_review', url=e['url'],
                       at=e['fetched_at'], sha256=e['sha256'], result='recorded_policy_incomplete_or_restricted', http_status=e['status']) for e in receipts])
    target.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    print('verified bounded access cases', len(access))


if __name__ == '__main__':
    main()
