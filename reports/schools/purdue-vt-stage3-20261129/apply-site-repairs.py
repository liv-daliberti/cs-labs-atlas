"""Apply this batch's manually specified, original-byte-verified website repairs."""
import argparse
import datetime
import gzip
import hashlib
import json
import sqlite3
import subprocess
import zlib
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import lab_websites as W


def source(school, sha):
    paths = W.capture_stores(school) + [P.data('school-captures.sqlite', school)]
    listings = P.data('listings-captures.sqlite', school)
    if listings.exists():
        paths.append(listings)
    recovered = P.data('cs-related-captures.sqlite', school)
    if recovered.exists():
        paths.append(recovered)
    for path in paths:
        con = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        try:
            tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
            if 'js_render' in tables:
                row = con.execute('select * from js_render where dom_sha256=? and raw_http=200 limit 1', (sha,)).fetchone()
                if row is not None:
                    row = dict(row)
                    body = zlib.decompress(row['dom_zlib'])
                    assert hashlib.sha256(body).hexdigest() == sha
                    assert hashlib.sha256(zlib.decompress(row['raw_zlib'])).hexdigest() == row['raw_sha256']
                    soup = BeautifulSoup(body, 'html.parser')
                    for tag in soup(['script', 'style', 'noscript']):
                        tag.decompose()
                    return dict(body=body, text=' '.join(soup.get_text(' ', strip=True).split()),
                                fetched_at=row['fetched_at'], sha256=sha, raw_source_sha256=row['raw_sha256'],
                                store=str(path), table='js_render', url=row['url'], capture_type='rendered_dom')
            for table in ('captures', 'live'):
                if table not in tables:
                    continue
                cols = {r[1] for r in con.execute(f'pragma table_info({table})')}
                if 'sha256' not in cols:
                    continue
                row = con.execute(f'select * from {table} where sha256=? limit 1', (sha,)).fetchone()
                if row is None:
                    continue
                row = dict(row)
                status = row.get('http_status', row.get('status'))
                if status != 200:
                    continue
                body = row.get('raw_zlib', row.get('content'))
                try:
                    original = zlib.decompress(body)
                except zlib.error:
                    original = body
                if hashlib.sha256(original).hexdigest() != sha:
                    raise ValueError(f'original source hash mismatch: {path} {sha}')
                view = gzip.decompress(original) if original.startswith(b'\x1f\x8b') else original
                if view.startswith(b'%PDF'):
                    parsed = subprocess.run(['pdftotext', '-layout', '-', '-'], input=view, capture_output=True, check=True)
                    return dict(body=view, text=' '.join(parsed.stdout.decode('utf-8', 'replace').split()),
                                fetched_at=row.get('fetched_at'), sha256=sha, store=str(path), table=table,
                                url=row.get('url') or row.get('page_url') or row.get('capture_url'), capture_type='original_pdf')
                soup = BeautifulSoup(view, 'html.parser')
                for tag in soup(['script', 'style', 'noscript']):
                    tag.decompose()
                return dict(body=view, text=' '.join(soup.get_text(' ', strip=True).split()),
                            fetched_at=row.get('fetched_at'), sha256=sha,
                            store=str(path), table=table,
                            url=row.get('url') or row.get('page_url') or row.get('capture_url'))
        finally:
            con.close()
    raise ValueError(f'no original HTTP-200 source for {sha}')


def remember(row, why):
    row.setdefault('stage3_previous_outcome', {k: row.get(k) for k in
                   ('url', 'sha256', 'reason_code', 'reason', 'coverage', 'evidence_gaps')})
    row['retained_review'] = dict(reviewer='codex-purdue-vt-stage3-1129',
                                  reviewed_on='2026-11-29', why=why)
    for key in ('review_note', 'rejected_url', 'rejected_reason', 'unverified_reason', 'linked_site'):
        row.pop(key, None)
    row['evidence_gaps'] = []


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('school')
    ap.add_argument('spec', type=Path)
    args = ap.parse_args()
    spec = json.loads(args.spec.read_text())
    path = P.data('lab-websites.json', args.school)
    # This task's writes belong to its worktree, never the shared main register.
    target = P.reviewed_path('lab-websites.json', args.school, code=Path.cwd())
    assert target.resolve().is_relative_to(Path.cwd())
    doc = json.loads(path.read_text())
    rows = {r['pi']: r for r in doc['labs']}
    for fix in spec.get('sites', []):
        row = rows[fix['pi']]
        page = source(args.school, fix['sha256'])
        for key in ('name_quote', 'tie_quote'):
            assert fix[key] in page['text'], (fix['pi'], key)
        checks = list(row.get('checks') or [])
        check = dict(source='web_search_reviewed', url=fix['url'], at=page['fetched_at'],
                     result='primary_page_names_pi_and_school', sha256=fix['sha256'],
                     name_quote=fix['name_quote'], tie_quote=fix['tie_quote'],
                     reviewer='codex-purdue-vt-stage3-1129')
        checks.append(check)
        remember(row, fix['why'])
        kind = fix.get('kind', 'pi_homepage')
        row.update(url=fix['url'], sha256=fix['sha256'], status='found' if kind == 'lab_site' else 'none_found',
                   kind=kind, reason_code='lab_site' if kind == 'lab_site' else 'pi_homepage_only_no_lab_site',
                   coverage='website', reason='Captured lab/group page.' if kind == 'lab_site' else 'Captured PI homepage used as the lab-page fallback.',
                   checks=checks, found_via='web_search_reviewed', official_link_status='recorded',
                   official_link_evidence=[check], verified=True,
                   evidence=dict(url=fix['url'], sha256=fix['sha256'],
                                 quote=fix['name_quote'] + ' | ' + fix['tie_quote']),
                   source_verification={k: page[k] for k in ('store', 'table', 'url', 'sha256')})
        row.pop('reason_type', None)
    for fix in spec.get('linked_sites', []):
        row = rows[fix['pi']]
        page = source(args.school, fix['sha256'])
        profile = source(args.school, fix['profile_sha256'])
        assert fix['name_quote'] in page['text'], fix['pi']
        assert any(W.normalized_link(u) == W.normalized_link(fix['url'])
                   for u, _label, _href in W.literal_links(profile['body'], fix['profile_url'])), fix['pi']
        check = dict(source='school_profile_link', url=fix['url'], on=fix['profile_url'],
                     at=profile['fetched_at'], sha256=fix['profile_sha256'], result='listed')
        assert W.official_check(check, fix['url'])
        remember(row, fix['why'])
        row.update(url=fix['url'], sha256=fix['sha256'], status='none_found', kind='pi_homepage',
                   coverage='website', reason_code='pi_homepage_only_no_lab_site',
                   reason='Named owned homepage linked by the captured official faculty profile.',
                   found_via='school_profile_link', listed_on=fix['profile_url'],
                   official_link_status='recorded', official_link_evidence=[check],
                   checks=list(row.get('checks') or []) + [check], verified=True,
                   evidence=dict(url=fix['url'], sha256=fix['sha256'], quote=fix['name_quote']),
                   source_verification=dict(owned={k: page[k] for k in ('store', 'table', 'url', 'sha256')},
                                            profile={k: profile[k] for k in ('store', 'table', 'url', 'sha256')}))
        if fix.get('reading_limit'):
            row['reading_limit'] = fix['reading_limit']
            row['stage6_reading_status'] = 'page_not_captured_or_unparseable'
        row.pop('reason_type', None)
    fetched = {}
    if spec.get('fetched'):
        for line in Path(spec['fetched']).read_text().splitlines():
            record = json.loads(line)
            fetched[W.normalized_link(record['url'])] = record
    refused = {'previous-host-refusal-no-retry', 'robots-disallowed', 'robots-unknown', 'wayback-only-host'}
    for name in spec.get('access_outcomes', []):
        row = rows[name]
        candidates = [c for c in row.get('official_profile_candidates', [])
                      if not W.selection_gaps(c['url'])]
        assert candidates, name
        records = [fetched[W.normalized_link(c['url'])] for c in candidates]
        assert all(r.get('error') in refused for r in records), name
        for c in candidates:
            profile = source(args.school, c['profile_sha256'])
            assert any(W.normalized_link(u) == W.normalized_link(c['url'])
                       for u, _label, _href in W.literal_links(profile['body'], c['profile_url'])), name
        checks = list(row.get('checks') or [])
        checks.extend(dict(source='candidate_site_review', url=r['url'], at=r['at'],
                           result=r['error'], status=r.get('status')) for r in records)
        remember(row, 'The complete recorded profile-linked candidate set has a documented access or collection-policy restriction. '
                      'This is a bounded access outcome, with the actual destinations retained, and makes no absence or archive-availability claim.')
        row.pop('url', None)
        row.pop('sha256', None)
        row.update(coverage='reason', status='none_found', reason_code='host_access_blocked',
                   reason_type='access_blocked', checks=checks,
                   linked_site_candidates=[c['url'] for c in candidates],
                   reason='The captured official profile links these candidate destinations, but their recorded access/policy outcomes prevent reading them: '
                          + '; '.join(f"{r['url']} ({r['error']}, {r['at']})" for r in records)
                          + '. No claim is made that a website does not exist or that an archive has no capture.')
    for fix in spec.get('bounded_outcomes', []):
        row = rows[fix['pi']]
        assert fix['reason_code'] in W.ABSENCE_REASONS
        checks = list(row.get('checks') or [])
        for evidence in fix['sources']:
            page = source(args.school, evidence['sha256'])
            if evidence.get('quote'):
                assert ' '.join(evidence['quote'].split()) in page['text'], fix['pi']
            checks.append(dict(source='reviewed_source_outcome', url=evidence['url'],
                               at=page['fetched_at'], sha256=evidence['sha256'],
                               result=fix['reason_code'], quote=evidence.get('quote')))
        assert fix['sources']
        for url in fix.get('access_urls', []):
            record = fetched[W.normalized_link(url)]
            assert record.get('error') in refused or record.get('status') == 403, (fix['pi'], url)
            checks.append(dict(source='candidate_site_review', url=url, at=record['at'],
                               result=record['error'], status=record.get('status')))
        remember(row, fix['why'])
        row.pop('url', None)
        row.pop('sha256', None)
        reason_type = ('access_blocked' if fix.get('access_urls') else
                       'other_institution' if fix['reason_code'] in ('site_at_other_institution', 'pi_left_school_site_moved') else
                       'search_no_eligible_site')
        row.update(coverage='reason', status='none_found', reason_code=fix['reason_code'],
                   reason_type=reason_type,
                   checks=checks, reason=fix['why'], reason_scope='Recorded source/access outcome only; no global absence or archive-availability claim.',
                   reviewed_outcome_sources=fix['sources'], linked_site_candidates=fix.get('access_urls', []))
    doc['stage3_source_repaired_at'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    target.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(dict(school=args.school, websites_repaired=len(spec.get('sites', [])),
                          access_outcomes=len(spec.get('access_outcomes', [])),
                          bounded_outcomes=len(spec.get('bounded_outcomes', [])), register=str(target))))


if __name__ == '__main__':
    main()
