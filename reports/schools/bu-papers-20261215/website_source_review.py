"""Apply explicit website decisions against original retained source bytes."""
import copy
import datetime
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urldefrag

from bs4 import BeautifulSoup

import atlas_paths as P
import census_overrides as CO
import lab_websites as W
from person_fetch import names_person


def source(spec):
    """Resolve an exact source URL/SHA without requesting anything."""
    url = urldefrag(spec['url'])[0]
    stores = [P.data('school-captures.sqlite', 'bu'), P.data('labpage-audit-captures.sqlite', 'bu')]
    if spec.get('source_db'):
        stores.insert(0, Path(spec['source_db']))
    for path in dict.fromkeys(stores):
        if not path.exists():
            continue
        with sqlite3.connect(f'file:{path}?mode=ro', uri=True) as db:
            tables = {r[0] for r in db.execute("select name from sqlite_master where type='table'")}
            sha = spec.get('sha256')
            if 'live' in tables:
                rows = db.execute('select url,status,sha256,fetched_at,raw_zlib from live where url=?' + (' and sha256=?' if sha else ''),
                                  (url, sha) if sha else (url,)).fetchall()
                for actual, status, digest, at, blob in rows:
                    if blob and (view := W.verified_capture_view(blob, digest)) is not None:
                        return dict(url=url, actual_url=actual, status=status, sha256=digest, at=at,
                                    source_db=str(path), source_table='live', body=view,
                                    text=' '.join(BeautifulSoup(view, 'html.parser').get_text(' ', strip=True).split()))
            if 'captures' not in tables:
                continue
            cols = {r[1] for r in db.execute('pragma table_info(captures)')}
            if 'content' in cols:
                query = 'select url,final_url,capture_url,status,sha256,fetched_at,content from captures where ' + ('sha256=?' if sha else '(url=? or final_url=? or capture_url=?)') + ' order by id desc'
                rows = db.execute(query, (sha,) if sha else (url, url, url)).fetchall()
                for actual, final, cap, status, digest, at, blob in rows:
                    bound = {key for u in [actual, final, cap] if u for key in [W.normalized_link(u), W.capture_document_link(u)]}
                    if W.normalized_link(url) not in bound and W.capture_document_link(url) not in bound:
                        continue
                    if blob and (view := W.verified_capture_view(blob, digest)) is not None:
                        return dict(url=url, actual_url=actual, final_url=final, capture_url=cap, status=status, sha256=digest, at=at,
                                    source_db=str(path), source_table='captures', body=view,
                                    text=' '.join(BeautifulSoup(view, 'html.parser').get_text(' ', strip=True).split()))
            elif 'raw_zlib' in cols and sha:
                rows = db.execute('select page_url,capture_url,http_status,sha256,fetched_at,raw_zlib from captures where sha256=?', (sha,)).fetchall()
                for actual, cap, status, digest, at, blob in rows:
                    bound = {key for u in [actual, cap] if u for key in [W.normalized_link(u), W.capture_document_link(u)]}
                    if W.normalized_link(url) not in bound and W.capture_document_link(url) not in bound:
                        continue
                    if blob and (view := W.verified_capture_view(blob, digest)) is not None:
                        return dict(url=url, actual_url=actual, capture_url=cap, status=status, sha256=digest, at=at,
                                    source_db=str(path), source_table='captures', body=view,
                                    text=' '.join(BeautifulSoup(view, 'html.parser').get_text(' ', strip=True).split()))
    raise ValueError('No verified original source: ' + url)


def receipt(src):
    return {k: v for k, v in src.items() if k not in {'body', 'text'}}


def main(plan_file):
    plan = json.loads(plan_file.read_text())
    path = P.data_w('lab-websites.json', 'bu')
    doc = json.loads(path.read_text())
    rows = {r['pi']: r for r in doc['labs']}
    pis = {r['pi']: r for r in json.loads(P.data('pis.json', 'bu').read_text())}
    overrides = CO.section('bu')
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    reviews = []
    for case in plan['rows']:
        name = case['pi']
        row = rows[name]
        prior = copy.deepcopy(row)
        checks = list(row.get('checks') or [])
        evidence = [source(s) for s in case.get('sources', [])]
        for src in evidence:
            checks.append(dict(source='reviewed_primary_source', url=src['url'], at=src['at'],
                               result='ok' if src['status'] == 200 else 'access_outcome', sha256=src['sha256'],
                               source_db=src['source_db'], source_table=src['source_table']))
        row['checks'] = checks
        if case['decision'] == 'website':
            page = source(case['page'])
            assert page['status'] == 200
            aliases = list(pis[name].get('names') or []) + list(overrides.get(name, {}).get('aliases') or [])
            ok, quote = names_person(page['body'], name, aliases)
            members = source(case['members']) if case.get('members') else None
            if not ok and members:
                assert members['status'] == 200
                ok, quote = names_person(members['body'], name, aliases)
                row['verified_via'] = dict(source='people_link', **receipt(members))
            if not ok and case.get('ownership_profile'):
                owner = source(case['ownership_profile'])
                owner_ok, owner_name = names_person(owner['body'], name, aliases)
                assert owner['status'] == 200 and owner_ok
                assert case['ownership_quote'] in owner['text']
                assert case['lab_quote'] in page['text']
                assert case['official_link']['href'] in owner['body'].decode('utf8', 'replace')
                ok, quote = True, case['ownership_quote']
                row['verified_via'] = dict(source='named_official_lab_director', **receipt(owner),
                                           quote=case['ownership_quote'], lab_quote=case['lab_quote'])
            assert ok, 'Source does not establish PI ownership: ' + name
            url = case['url']
            if prior.get('url') != url:
                row['students'] = dict(page_status='pending_review')
                row['papers'] = dict(pubs_page_status='pending_review')
                for k in ['people_page', 'alumni_page', 'pubs_page']:
                    row.pop(k, None)
            for k in ['evidence_gaps', 'review_note', 'unverified_reason', 'rejected_url', 'rejected_reason', 'reason_type', 'linked_site']:
                row.pop(k, None)
            row.update(url=url, sha256=page['sha256'], coverage='website', status='found',
                       kind=case['kind'], reason_code='lab_site' if case['kind'] == 'lab_site' else 'pi_homepage_only_no_lab_site',
                       reason=case['why'], verified=True, verified_by='source_review', verification_quote=quote,
                       found_via=case.get('found_via') or prior.get('found_via') or 'reviewed_owned_source',
                       evidence=receipt(page))
            if page.get('capture_url'):
                row['evidence_scope'] = 'Historical source at the explicit capture URL/date; current live availability is not asserted.'
            else:
                row.pop('evidence_scope', None)
            row['checks'].append(dict(source='candidate_site', url=url, at=page['at'], result='ok', sha256=page['sha256']))
            if members:
                row['people_page'] = members['url']
                row['checks'].append(dict(source='people_link', url=members['url'], on=url, at=members['at'], result='ok', sha256=members['sha256']))
            if case.get('official_link'):
                link = case['official_link']
                src = source(link['source'])
                href = link['href']
                assert href in src['body'].decode('utf8', 'replace')
                check = dict(source='school_profile_link', url=url, linked_url=href, on=src['url'], at=src['at'], result='listed',
                             anchor=link['anchor'], source_sha256=src['sha256'], source_capture_url=src.get('capture_url'),
                             source_db=src['source_db'], source_table=src['source_table'])
                assert W.official_check(check, url), name
                row.update(official_link_status='recorded', official_link_evidence=[check], listed_on=src['url'])
                row['checks'].append(check)
            elif case.get('official_pages_read'):
                pages = [source(s) for s in case['official_pages_read']]
                for src in pages:
                    assert src['status'] == 200
                    soup = BeautifulSoup(src['body'], 'html.parser')
                    assert not any(W.normalized_link(a.get('href')) == W.normalized_link(url) for a in soup.find_all('a', href=True)), name
                check = dict(source='official_link_absent_reviewed', url=url, at=now, result='no_link_on_official_pages',
                             pages_read=[dict(url=s['url'], at=s['at'], sha256=s['sha256'], source_db=s['source_db'], source_table=s['source_table']) for s in pages],
                             reason='These exact named official profiles were read and do not link this selected address; this does not assert absence of other sites.')
                assert W.official_absence_check(check, url)
                row.update(official_link_status='absent_reviewed', official_link_evidence=[check])
                row['checks'].append(check)
            else:
                assert case.get('primary_self_tie'), name
                assert case['primary_self_tie'] in page['text']
                check = dict(source='web_search_reviewed', url=url, at=now, result='primary_page_names_pi_and_uw', reviewer=plan['reviewer'],
                             sha256=page['sha256'], name_quote=case['name_quote'], tie_quote=case['primary_self_tie'], note=case['why'])
                assert case['name_quote'] in page['text']
                row.update(official_link_status='recorded', official_link_evidence=[check])
                row['checks'].append(check)
        else:
            assert case['reason_code'] in W.ABSENCE_REASONS
            if row.get('url'):
                row['rejected_url'] = row['url']
            if row.get('evidence'):
                row['rejected_evidence'] = row['evidence']
            for k in ['url', 'sha256', 'kind', 'verified', 'official_link_status', 'official_link_evidence', 'evidence_gaps', 'review_note', 'unverified_reason', 'people_page', 'alumni_page', 'pubs_page', 'evidence', 'verified_by', 'verification_quote', 'verified_via', 'found_via', 'listed_on', 'linked_site']:
                row.pop(k, None)
            row['students'] = dict(page_status='no_eligible_lab_site')
            row['papers'] = dict(pubs_page_status='no_eligible_lab_site')
            if case.get('rejected_candidate_url'):
                row['rejected_candidate_url'] = case['rejected_candidate_url']
            row.update(coverage='reason', status='none_found', reason_code=case['reason_code'], reason_type=case['reason_type'], reason=case['why'])
            if case.get('linked_site'):
                row['linked_site'] = case['linked_site']
            row['reason_scope'] = 'Documented source search/access outcome; not an assertion that no other website exists.'
        row['retained_review'] = dict(reviewer=plan['reviewer'], reviewed_on=now[:10], why=case['why'])
        row['source_review'] = dict(sources=[receipt(s) for s in evidence], plan_sha256=hashlib.sha256(plan_file.read_bytes()).hexdigest())
        row['checked_at'] = now
        reviews.append(dict(pi=name, before=prior, after=copy.deepcopy(row)))
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    output = P.SCRATCH / 'bu-s34-papers-20261215' / 'website-repairs-applied.json'
    output.write_text(json.dumps(reviews, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(repaired=len(reviews), remaining=W.gate(doc, list(pis)), counts=W.counts(doc))))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
