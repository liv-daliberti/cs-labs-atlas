"""Select captured websites and scoped access outcomes from immutable originals."""
import base64
import gzip
import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
import atlas_paths as P
import lab_websites as W

out = Path(os.environ['CISPA_REPORT'])
packet = out.parent.parent / 'cispa-independent-20261214/source-packet-v4'
facts = json.loads((packet / 'source-facts.json').read_text())
assert hashlib.sha256((packet / 'source-facts.json').read_bytes()).hexdigest() == '531f654616bca7acb4257fe9060764c554381547afde97bea295d5656c4b18c2'
originals = json.load(gzip.open(packet / 'source-originals.json.gz', 'rt'))
for sha, encoded in originals.items():
    assert hashlib.sha256(base64.b64decode(encoded)).hexdigest() == sha
rows = {r['pi']: r for r in json.loads((out / 'lab-websites-worker-candidate.json').read_text())['labs']}
fact_rows = {r['pi']: r for r in facts['rows']}
reviews = []
choices = {
    'Michael Backes': 'https://cispa.de/en/research/groups/backes',
    'Yang Zhang': 'https://cispa.de/en/research/groups/zhang',
    'Krikamol Muandet': 'https://cispa.de/en/research/groups/muandet',
    'Cristian-Alexandru Staicu': 'https://cispa.de/en/research/groups/staicu',
    'Xiao Zhang': 'https://xiao-zhang.net/',
    'Moritz Schloegel': 'https://mschloegel.me/',
    'Cristina Garbacea': 'https://cristinagarbacea.com/',
    'Abdullah Giray Yağlıkçı': 'https://agyaglikci.github.io/',
    'Lea Schönherr': 'https://cispa.de/en/research/groups/schoenherr',
    'Wouter Lueks': 'https://wouterlueks.nl/',
    'Ana-Maria Crețu': 'https://ana-mariacretu.github.io/',
    'Marcel Böhme': 'https://mboehme.github.io/',
    'Ruijie Meng': 'https://mengrj.github.io/',
    'Maximiliane Windl': 'https://maximiliane-windl.com/',
    'Antoine Joux': 'https://cispa.de/en/research/groups/joux',
    'Thorsten Holz': 'https://cispa.de/en/research/groups/holz',
    'Julian Loss': 'https://cispa.de/en/research/groups/loss',
    'Ali Abbasi': 'https://cispa.de/en/research/groups/abbasi',
    'Nico Döttling': 'https://cispa.de/en/research/groups/doettling',
}


def text_of(source):
    return ' '.join(BeautifulSoup(W.capture_body_view(base64.b64decode(originals[source['sha256']])), 'html.parser').stripped_strings)


for name, url in choices.items():
    source = next(s for s in fact_rows[name]['sources'] if s['url'].rstrip('/') == url.rstrip('/'))
    text = text_of(source)
    name_quote = {'Cristina Garbacea': 'Cristina Gârbacea', 'Ana-Maria Crețu': 'Ana-Maria Cretu'}.get(name, name)
    assert name_quote in text, (name, 'literal name')
    tie = re.search(r'CISPA', text)
    assert tie, (name, 'school tie')
    tie_quote = text[max(0, tie.start() - 70):tie.end() + 140]
    soup = BeautifulSoup(W.capture_body_view(base64.b64decode(originals[source['sha256']])), 'html.parser')
    headings = ([soup.title.get_text(' ', strip=True)] if soup.title else []) + [h.get_text(' ', strip=True) for h in soup.select('h1,h2,h3,h4')]
    # The captured heading inventory includes talks, publications and employer
    # captions. Only the site's own title qualifies by default. Windl's own
    # first-person group description is an additional explicit group heading.
    kind_parts = headings[:1]
    if name == 'Maximiliane Windl':
        kind_parts += [h for h in headings if 'My group develops intelligent environments' in h]
        assert len(kind_parts) == 2
    heading_text = ' | '.join(kind_parts)
    kind = W.site_kind(url, heading_text, W.school_domains('cispa'), W.dept_hosts('cispa'))
    note = 'Own site title / explicit first-person group description; external event titles and institutional affiliation captions excluded; group heading: ' + heading_text
    reviews.append(dict(person=name, url=url, decision='website_found', sha256=source['sha256'], name_quote=name_quote,
                        tie_quote=tie_quote, at=source['fetched_at'], reviewer='codex-cispa-1214', reviewed_on='2026-12-14',
                        reason='Actual owned original names the PI and explicitly states the CISPA tie.',
                        kind_review=dict(sha256=source['sha256'], reviewer='codex-cispa-1214', note=note)))
    check = dict(source='web_search_reviewed', url=url, at=source['fetched_at'], sha256=source['sha256'],
                 name_quote=name_quote, tie_quote=tie_quote, reviewer='codex-cispa-1214', result='primary_owned_page_read')
    r = rows[name]
    r['upstream_checks'] = r.get('checks', [])
    r['upstream_check_scope'] = 'Historical discovery-tool return codes; not certification of every target transport response.'
    r['checks'] = []
    previous = {k: r[k] for k in ['url', 'sha256', 'evidence', 'people_page', 'pubs_page', 'alumni_page',
                                  'students_page_status', 'papers_page_status', 'reviewed_kind', 'access_evidence'] if k in r}
    if previous:
        r.setdefault('upstream_selection_history', []).append(previous)
    for field in ['people_page', 'pubs_page', 'alumni_page', 'reviewed_kind', 'access_evidence']:
        r.pop(field, None)
    r.update(evidence=dict(url=source['actual_document_url'], sha256=source['sha256'], quote=name_quote,
                           original_url=url, source_fetched_at=source['fetched_at']),
             students_page_status='pending_review', papers_page_status='pending_review',
             source_heading_quote_parts=headings, kind_heading_quote_parts=kind_parts)
    r.setdefault('checks', []).extend([check, dict(source='candidate_site', url=url, at=source['fetched_at'], result='ok', sha256=source['sha256'], capture_url=source.get('capture_url'))])
    r.update(url=url, sha256=source['sha256'], coverage='website', status='found', kind=kind,
             reason_code='lab_site' if kind == 'lab_site' else 'pi_homepage_only_no_lab_site',
             reason='Captured actual group site.' if kind == 'lab_site' else 'Captured named personal homepage.',
             official_link_status='recorded', official_link_evidence=[check], found_via='web_search_reviewed')
    for field in ['reason_type', 'review_note', 'evidence_gaps', 'blocked_source_url', 'unverified_reason']:
        r.pop(field, None)

for name in ['Wolfgang Paul', 'Bernt Schiele', 'Philipp Slusallek', 'Karl Wüst', 'Priyanka Golia', 'Tatjana Chavdarova', 'Adam Edward Kortylewski', 'Franziska Boenisch']:
    source = next(s for s in fact_rows[name]['sources'] if s['source_kind_observation'] == 'own_site_source_observation')
    text = text_of(source)
    r = rows[name]
    r['upstream_checks'] = r.get('checks', [])
    r['upstream_check_scope'] = 'Historical discovery-tool return codes; active outcome is the newly read named page.'
    r['checks'] = []
    r.update(coverage='reason', status='none_found', reason_code='site_at_other_institution', reason_type='search_scope',
             reason='The captured named page identifies the PI with another current academic or research institution. The separately sourced historical CISPA role remains valid. This records the captured page scope, not a current CISPA lab page or an unstated departure date.',
             reason_scope='Current captured page and historical CISPA role are separate observations; historical homepage availability is not asserted.',
             rejected_url=source['url'], rejected_sha256=source['sha256'])
    r.setdefault('checks', []).append(dict(source='current_academic_page_source_review', url=source['url'],
                                           at=source['fetched_at'], sha256=source['sha256'], result='other_academic_unit_read', quote=text[:280]))
    r.pop('review_note', None)
    if r.get('access_evidence'):
        r['upstream_access_evidence'] = r.pop('access_evidence')

source = next(s for s in fact_rows['Stefan Nürnberger']['sources'] if 'expo2025.pnptc.events' in s['url'])
quote = 'Before founding Veecle, Stefan had a professor position for Automotive Security at the Helmholtz Research Centre for Information Security'
assert quote in text_of(source)
r = rows['Stefan Nürnberger']
r.update(coverage='reason', status='none_found', reason_code='pi_left_school_site_moved', reason_type='explicit_former_role',
         reason='The named dated biography describes Veecle leadership and explicitly says the information-security professorship preceded founding Veecle. This is a company/speaker presence, not a captured school lab page. Exact departure date and historical homepage availability remain unknown.',
         source_biography_url=source['url'], source_biography_sha256=source['sha256'])
r.setdefault('checks', []).append(dict(source='named_primary_biography', url=source['url'], at=source['fetched_at'], sha256=source['sha256'], result='explicit_former_professorship', quote=quote))
r.pop('review_note', None)

for name, r in rows.items():
    if r.get('reason_type') != 'access_blocked':
        continue
    archived_profiles = [s for s in fact_rows.get(name, {}).get('sources', [])
                         if s.get('source_kind_observation') == 'archived_official_profile_link_source_not_homepage']
    if archived_profiles:
        r['archived_profile_discovery_sources'] = [{k: s.get(k) for k in ['url', 'capture_url', 'sha256', 'fetched_at']}
                                                  for s in archived_profiles]
        r['reason'] = ('The recorded live source restriction remains documented. An actual archived official profile is retained as a discovery document, not accepted as a lab/home webpage. '
                       'Individual source and archive outcomes remain visible; this records restricted access to unaccepted lab-page sources, not absence of a site or archive.')
        for s in archived_profiles:
            r.setdefault('checks', []).append(dict(source='archived_official_profile', url=s['url'], capture_url=s['capture_url'], at=s['fetched_at'], sha256=s['sha256'], result='ok_wayback_discovery_source'))

r = rows['Rahaf Aljundi']
receipt = next(x for x in facts['live_probe_receipts'] if x['person'] == 'Rahaf Aljundi' and x.get('error') == 'robots-unknown')
r.update(coverage='reason', status='none_found', reason_code='host_access_blocked', reason_type='access_blocked', blocked_source_url=receipt['url'],
         reason='The independently found candidate personal URL could not be read because robots permission was unavailable. No body, website ownership, website absence or archive absence is claimed.',
         reason_scope='Exact recorded candidate-host policy outcome only.')
r.setdefault('checks', []).append(dict(source='candidate_site', url=receipt['url'], at=receipt['at'], result='robots_unknown', error=receipt['error']))
r.pop('review_note', None)

with sqlite3.connect((packet / 'captures-cispa.sqlite').as_uri() + '?mode=ro', uri=True) as con:
    refusal = con.execute("select url,sha256,fetched_at,content from captures where url=? and status=403 and sha256=?",
        ('https://cispa.de/en/research/groups/meng', 'bedddb6fea96e98dbdbb8757c96ba41974484c02bc1182e1cfbf3244c6dbfa45')).fetchone()
    assert refusal and W.verified_capture_view(refusal[3], refusal[1]) is not None
for name, r in rows.items():
    if r.get('reason_type') != 'access_blocked':
        continue
    target = r['blocked_source_url']
    r['upstream_checks'] = r.get('checks', [])
    r['upstream_access_evidence'] = r.pop('access_evidence', [])
    if (urlsplit(target).hostname or '').removeprefix('www.') == 'cispa.de':
        active = dict(source='shared_host_refusal_policy', url=refusal[0], sha256=refusal[1], at=refusal[2],
                      result='prior_host_http_403_target_not_requested', blocked_candidate_url=target,
                      target_body_requested=False, status_applies_to=refusal[0])
        reason = 'The retained HTTP403 is from the cited shared-host group URL. The later candidate request was not performed under that host stop; it did not itself return a recorded403. Archived profile/discovery originals and bounded archive outcomes remain separate. No site or archive absence is asserted.'
    elif name == 'Rahaf Aljundi':
        event = next(x for x in facts['live_probe_receipts'] if x['person'] == name and x.get('error') == 'robots-unknown')
        active = dict(source='candidate_prefetch_policy', url=target, at=event['at'],
                      result='robots_permission_unknown_target_not_requested', target_body_requested=False)
        reason = 'The recorded prefetch policy check found robots permission unavailable for the candidate host. No candidate-body request or response is certified, and no ownership, website absence or archive absence is asserted.'
    else:
        target_facts = next(t for t in fact_rows[name]['candidate_target_observations'] if t['url'] == target)
        robot = max(target_facts['robots_receipts'], key=lambda x: x.get('fetched_at') or '')
        assert robot['allowed'] is False, (name, 'latest retained permission does not block')
        active = {k: robot.get(k) for k in ['url', 'sha256', 'status', 'error']}
        active.update(source='robots_permission_policy', at=robot['fetched_at'],
                      result='permission_refused_or_unavailable_target_not_requested',
                      blocked_candidate_url=target, target_body_requested=False,
                      status_applies_to=robot['robots_url'], allowed=False)
        reason = 'The recorded HTTP status belongs to the cited robots document, not the candidate homepage. The retained policy reader could not grant permission, so the target body was not fetched in that check. Earlier source/archive observations remain history; no website or archive absence is asserted.'
    r.update(checks=[active], access_evidence=[active], reason=reason,
             reason_scope='Actual cited host/robots policy event and an unperformed target request are explicitly distinguished.')

private = Path(os.environ['CISPA_PRIVATE_ROOT']).resolve()
dst = P.data_w('labpage-audit-captures.sqlite', 'cispa')
assert dst.resolve().is_relative_to(private)
manifest = json.loads((packet / 'MANIFEST.json').read_text())
assert hashlib.sha256((packet / 'captures-cispa.sqlite').read_bytes()).hexdigest() == manifest['files']['captures-cispa.sqlite']['sha256']
with sqlite3.connect((packet / 'captures-cispa.sqlite').as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(dst) as dest:
    src.backup(dest)
P.data_w('person-website-review.json', 'cispa').write_text(json.dumps(dict(rows=reviews), ensure_ascii=False, indent=2) + '\n')
doc = W.verify_websites('cispa', dict(school='cispa', pi_keys=sorted(rows), labs=list(rows.values())))
P.data_w('lab-websites.json', 'cispa').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
result = dict(counts=W.counts(doc), problems=W.gate(doc, rows))
(out / 'websites-source-repair-summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False), flush=True)
