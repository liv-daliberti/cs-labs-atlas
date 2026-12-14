"""Author one private source-qualified website repair batch, preserving history."""
import hashlib
import json
import os
import sqlite3
from pathlib import Path

import atlas_paths as P
import lab_websites as W

out = Path(os.environ['MBZUAI_REPORT'])
packet = out.parent.parent / 'mbzuai-independent-20261214/sealed-v1'
assert hashlib.sha256((packet / 'MANIFEST.json').read_bytes()).hexdigest() == '6fcaa4d623ab1873ca1862840bcba6cd8d90742e29a3084208973db1cd63ea1a'
manifest = json.loads((packet / 'MANIFEST.json').read_text())
for filename, record in manifest['files'].items():
    assert hashlib.sha256((packet / filename).read_bytes()).hexdigest() == record['sha256'], filename
selected = json.loads((packet / 'whole78-site-source-review.json').read_text())
reason_facts = {r['pi']: r for r in json.loads((packet / 'whole31-reason-source-review.json').read_text())}
all_facts = {r['pi']: r for r in json.loads((packet / 'owned-and-official-source-facts.json').read_text())['rows']}
doc = json.loads((packet / 'lab-websites.json').read_text())
rows = {r['pi']: r for r in doc['labs']}
reviews = json.loads((packet / 'person-website-review.json').read_text())['rows']
private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
destination = P.data_w('labpage-audit-captures.sqlite', 'mbzuai')
assert destination.resolve().is_relative_to(private)
capsule = packet / 'verified-source-captures.sqlite'
with sqlite3.connect(capsule.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(destination) as dst:
    src.backup(dst)


def source_text(source):
    text = source.get('text')
    assert isinstance(text, str) and source['raw_sha_verified']
    return text


def archive_active(row):
    fields = ['url', 'sha256', 'kind', 'reason', 'reason_code', 'evidence', 'people_page', 'pubs_page',
              'alumni_page', 'reviewed_kind', 'access_evidence', 'official_link_evidence', 'checks']
    row.setdefault('upstream_source_history', []).append({k: row[k] for k in fields if k in row})


for fact in selected:
    name, source = fact['pi'], fact['source']
    row = rows[name]
    carrier = None
    if row['url'] != source['url'] and 'web.archive.org/web/' in row['url']:
        archived = row['url']
        carrier = archived
        assert W.capture_document_link(archived) == W.normalized_link(source['url'])
        archive_active(row)
        row.update(url=source['url'], source_capture_url=archived,
                   evidence=dict(url=archived, original_url=source['url'], sha256=source['sha256']),
                   classification_scope='Underlying original site; archive wrapper is the retained source carrier, never a department short path.')
        row.setdefault('checks', []).append(dict(source='candidate_site', url=source['url'], capture_url=archived,
                                                at=source['fetched_at'], result='ok_wayback', sha256=source['sha256']))
        # Review lookup is keyed by (person, URL). An old positive discovery
        # at the archive carrier would otherwise restore that outer URL and
        # classify /web/ again. Preserve its exact prior form as history.
        for review in reviews:
            if review.get('person') == name and review.get('url') == archived:
                prior = dict(review)
                review.update(url=source['url'], source_capture_url=archived, upstream_source_review=prior)
    parts = fact['qualified_own_title_heading_parts']
    kind = W.site_kind(source['url'], ' | '.join(parts), W.school_domains('mbzuai'), W.dept_hosts('mbzuai'), lists_members=fact['lists_members'])
    assert kind == fact['actual_site_kind_classifier_output'], (name, kind, fact['actual_site_kind_classifier_output'])
    note = ('Source-qualified own headings and own named roster only; lists members: ' + str(fact['lists_members'])
            + '; group heading: ' + ' | '.join(parts))
    kind_review = dict(sha256=row['sha256'], reviewer='codex-mbzuai-1214', note=note,
                       full_heading_inventory=fact['full_heading_inventory'])
    row['reviewed_kind'] = kind_review
    row.update(kind=kind, reason_code='lab_site' if kind == 'lab_site' else 'pi_homepage_only_no_lab_site',
               reason='Captured actual owned lab/group site.' if kind == 'lab_site' else 'Captured actual named personal homepage.')
    review = dict(person=name, url=row['url'], decision='website_found', sha256=row['sha256'],
                  reviewer='codex-mbzuai-1214', reviewed_on='2026-12-14', kind_review=kind_review,
                  reason='Whole-source own heading/roster review; personal-path precedence retained.')
    if carrier:
        assert name in source_text(source) and 'MBZUAI' in source_text(source)
        review.update(at=source['fetched_at'], name_quote=name, tie_quote='MBZUAI', source_capture_url=carrier)
    reviews.append(review)

# A real retained homepage replaces the standalone CV. The CV remains identity
# and appointment evidence, including its explicit Tim/Timothy full-name bridge.
name = 'Timothy Baldwin'
supplement = packet.parent / 'tim-home-supplement/source-facts.json'
assert hashlib.sha256(supplement.read_bytes()).hexdigest() == '4c842af42388ce255e89cc2ac976ebad7e254f2be1784c72cbb6d6169cc20ce7'
tim = json.loads(supplement.read_text())['rows'][0]
assert tim['pi'] == name
source = next(s for s in tim['sources'] if s['url'] == 'https://eltimster.github.io/www/')
text = source_text(source)
assert 'MBZUAI' in text and 'Tim Baldwin' in text
assert tim['homepage_own_roster']['actual_named_own_members']
assert W.site_kind(source['url'], ' | '.join(tim['qualified_own_heading_parts']), W.school_domains('mbzuai'), W.dept_hosts('mbzuai'), lists_members=True) == 'lab_site'
kind_review = dict(sha256=source['sha256'], reviewer='codex-mbzuai-1214',
                   note='Source-qualified own named staff/student roster; lists members: True; group heading: Tim Baldwin | Staff | Students',
                   source_facts_sha256=hashlib.sha256(supplement.read_bytes()).hexdigest(),
                   name_bridge=tim['name_bridge'])
row = rows[name]
archive_active(row)
for field in ['people_page', 'pubs_page', 'alumni_page', 'reviewed_kind', 'access_evidence']:
    row.pop(field, None)
row.update(url=source['url'], sha256=source['sha256'], kind='lab_site', coverage='website', status='found',
           reason_code='lab_site', reason='Captured named scholarly homepage with actual own staff/student roster; reciprocal linked CV supplies the full-name bridge.',
           reviewed_kind=kind_review,
           evidence=dict(url=source.get('capture_url') or source['url'], sha256=source['sha256'], quote='Tim Baldwin'),
           papers_page_status='pending_review', students_page_status='pending_review', found_via='web_search_reviewed',
           checks=[dict(source='web_search_reviewed', url=source['url'], at=source['fetched_at'], result='primary_owned_page_read',
                        sha256=source['sha256'], name_quote='Tim Baldwin', tie_quote='MBZUAI', reviewer='codex-mbzuai-1214')])
reviews.append(dict(person=name, url=source['url'], sha256=source['sha256'], decision='verified',
                    reviewer='codex-mbzuai-1214', reviewed_on='2026-12-14', at=source['fetched_at'],
                    reason='Exact original named Tim Baldwin homepage, reciprocal full CV naming Timothy John Baldwin, and literal link to canonical Timothy Baldwin official profile establish this same owner; actual own MBZUAI staff/student roster read.',
                    name_quote='Tim Baldwin', tie_quote='MBZUAI',
                    kind_review=kind_review))

# The selected Hang page describes its MBZUAI role as prior and its current
# Wuhan role. This is a page-selection scope, never an inferred departure date.
name = 'Hang Dai'
source = next(f['source'] for f in selected if f['pi'] == name)
text = source_text(source)
assert 'Wuhan' in text and 'MBZUAI' in text
row = rows[name]
archive_active(row)
row.update(coverage='reason', status='none_found', reason_code='site_at_other_institution', reason_type='search_scope',
           reason='The retained owned page describes the current Wuhan role and the MBZUAI assistant-professor role as previous. It does not establish an eligible current MBZUAI lab page; no departure date or absence of other sites is inferred.',
           source_scope_evidence=dict(url=source['url'], sha256=source['sha256'], quote_parts=['Wuhan', 'MBZUAI']))
row['checks'] = [dict(source='owned_source_scope_review', url=source['url'], sha256=source['sha256'], at=source['fetched_at'],
                      result='current_Wuhan_and_prior_MBZUAI_roles_read_no_departure_date_inferred')]
for field in ['url', 'sha256', 'kind', 'reviewed_kind', 'people_page', 'pubs_page', 'alumni_page', 'access_evidence']:
    row.pop(field, None)

for name in ['Shangsong Liang', 'Abdulmotaleb El Saddik', 'Eran Segal', 'Arnak Dalalyan']:
    row = rows[name]
    archive_active(row)
    fact = reason_facts[name]
    if name == 'Shangsong Liang':
        source = next(s for s in fact['source_observations'] if s['title'] == 'Google Drive: Sign-in')
        evidence = dict(kind='actual_captured_login_wall', url=source['url'], sha256=source['sha256'], status=200,
                        quote='Google Drive: Sign-in', at=source['fetched_at'])
        reason = 'The retained candidate body is an HTTP200 Google Drive sign-in page, not a named scholarly page. This establishes a content-access wall only; ownership, institution, website absence and other archive availability remain unasserted.'
        checks = [dict(source='candidate_site', url=source['url'], sha256=source['sha256'], at=source['fetched_at'],
                       status=200, result='captured_HTTP200_login_wall')]
    elif name == 'Arnak Dalalyan':
        evidence = dict(kind='retained_robots_permission_records', receipts=fact['actual_policy_receipts'],
                        parked_archive=fact['actual_parked_archive'])
        reason = 'The cited candidate-host robots checks failed TLS and granted no usable permission. A retained archive exists but is a parked-domain page. Neither site death nor absence of qualifying historical archives is established.'
        checks = [dict(source='candidate_prefetch_policy', url='https://' + r['host'] + '/robots.txt',
                       at=r['fetched_at'], result='robots_permission_unavailable_TLS_error',
                       target_body_requested=False, collector_status=r['status'], error=r['body']) for r in fact['actual_policy_receipts']]
    else:
        receipt = fact['actual_policy_receipt']
        evidence = dict(kind='retained_robots_permission_record', url='https://' + receipt['host'] + '/robots.txt',
                        status=receipt['status'], at=receipt['fetched_at'], target_body_requested=False,
                        status_applies_to='robots document only', source_receipt=receipt)
        if name == 'Eran Segal':
            evidence.update(additional_robots_original=fact['additional_robots_original'], actual_external_archive=fact['actual_external_archive'])
        reason = ('The retained robots permission check belongs to the cited robots document, not a candidate-page response. It did not grant permission for the target body. '
                  + ('The separate Weizmann archive has no MBZUAI tie. ' if name == 'Eran Segal' else 'The metaverse target is a prior discovery lead; no literal link from the cited faculty-profile original is claimed. ')
                  + 'Only these bounded observations are asserted; other archive availability and website absence remain unknown.')
        checks = [dict(source='candidate_prefetch_policy', url=evidence['url'], at=receipt['fetched_at'],
                       result='robots_permission_unavailable', status=receipt['status'],
                       status_applies_to='robots document only', target_body_requested=False)]
    row.update(coverage='reason', status='none_found', reason_code='host_access_blocked', reason_type='access_blocked',
               reason=reason, access_evidence=evidence, checks=checks)
    for field in ['url', 'sha256', 'kind', 'reviewed_kind', 'review_note', 'found_via', 'listed_on',
                  'official_link_status', 'official_link_evidence', 'unverified_reason', 'evidence_gaps']:
        row.pop(field, None)

# Actual 200 JS shells are not a host refusal or proof of website absence.
# Keep this one row visibly pending until the bounded readable-source pass ends.
row = rows['Mohammad Yaqub']
archive_active(row)
row.update(coverage='pending', reason_type='source_review_pending', reason_code='source_review_pending',
           reason='The actual linked lab originals are HTTP200 JavaScript shells. Readable owned-content review remains pending; no host denial or archive exhaustion is asserted.')
for field in ['url', 'sha256', 'kind', 'access_evidence', 'reviewed_kind']:
    row.pop(field, None)

# Preserve superseded manual reviews in the source packet; active current rows
# cannot be overwritten by an older absence/kind decision during verification.
changed_reasons = {'Hang Dai', 'Mohammad Yaqub', 'Shangsong Liang', 'Abdulmotaleb El Saddik', 'Eran Segal', 'Arnak Dalalyan'}
reviews = [r for r in reviews if r.get('person') not in changed_reasons]
P.data_w('person-website-review.json', 'mbzuai').write_text(json.dumps(dict(school='mbzuai', rows=reviews), ensure_ascii=False, indent=2) + '\n')
doc['labs'] = list(rows.values())
doc = W.verify_websites('mbzuai', doc)
P.data_w('lab-websites.json', 'mbzuai').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
(out / 'website-repair-candidate-summary.json').write_text(json.dumps(dict(counts=W.counts(doc), problems=W.gate(doc, rows)), ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(counts=W.counts(doc), problems=W.gate(doc, rows)), ensure_ascii=False))
