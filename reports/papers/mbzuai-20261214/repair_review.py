"""Replay complete publisher originals and propose exact date/edition repairs.

Run with --write only after the entire source collection is sealed. Unresolved
claims stay explicit holds, never invented dates, school affiliations or editions.
The complete recovered batch remains unaccepted pending independent review.
"""
import argparse
import collections
import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
from pathlib import Path

import atlas_paths as P
from pihier import publication_dates as D
from pihier.common import ndoi, norm_title
from pihier.names import Name
from pihier.source_metadata import digest, _source_names

args = argparse.ArgumentParser()
args.add_argument('--write', action='store_true')
args.add_argument('--pilot', action='store_true', help='Private diagnostic build only; never canonical acceptance.')
options = args.parse_args()
out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
assert P.CODE.resolve() == private and P.overlay_main() is not None
receipt_path = Path(os.environ.get('MBZUAI_PUBLISHER_RECEIPTS', out / 'publisher-receipts.json'))
receipts = json.loads(receipt_path.read_text())
targets = json.loads((out / 'targets.json').read_text())
complete = len(receipts) == len(targets) and {r['url'] for r in receipts} == {t['url'] for t in targets}
if options.write:
    assert complete or options.pilot, 'Finish and seal the complete publisher source class before writing final reviewed inputs.'
sources = {r['doi']: r for r in receipts if r['status'] == 200}
variants = json.load(gzip.open(out / 'all-native-source-variants.json.gz', 'rt'))
rows = [json.loads(s) for s in gzip.open(out / 'original-native-rows.jsonl.gz', 'rt') if s.strip()]
by_work = collections.defaultdict(list)
for row in rows:
    by_work[row['oa']].append(row)
source_dir = P.store('mbzuai') / 'metadata/publication-date-sources'
assert source_dir.parent.resolve().is_relative_to(private)
source_dir.mkdir(exist_ok=True)
assert source_dir.resolve().is_relative_to(private)
today = datetime.date.today().isoformat()
worker = os.environ.get('ATLAS_SESSION', 'codex-brown-stage4-20261214')
decisions, findings, claims = [], [], {}
bindings = json.loads(P.data('identity-bindings-school.json', 'mbzuai').read_text())


def evidence(record, raw, message):
    text = raw.decode('utf-8')
    at = next((text.find('"' + field + '"') for field in ['published-online', 'published-print', 'published', 'issued']
               if text.find('"' + field + '"') >= 0), 0)
    quote = text[max(0, at):at + 220]
    return dict(url=record['url'], sha256=record['sha256'], quote=quote,
                source_kind='publisher_deposit', DOI=message['DOI'])


def hold(row, reason, proof):
    key = row['pi'], row['oa']
    if key not in claims:
        claims[key] = dict(id='mbzuai-r2-' + hashlib.sha256((row['pi'] + row['oa']).encode()).hexdigest()[:16],
                           pi=row['pi'], match=dict(oa=row['oa'], **({'doi': row['doi']} if row.get('doi') else {})),
                           decision='hold', why=reason, reviewed_by=worker, reviewed_at=today, evidence=[proof])
    else:
        claims[key]['why'] += ' ' + reason
        if proof not in claims[key]['evidence']:
            claims[key]['evidence'].append(proof)


for identifier, group in sorted(by_work.items()):
    raw_candidates = list(variants[identifier].values())
    # The sweep is first, matching native selection precedence. Its complete
    # source is frozen; an unexpected build-time preimage stops the build.
    work = next((w for w in raw_candidates if _source_names(w) == group[0]['byline']), raw_candidates[0])
    doi = ndoi(work.get('doi'))
    record = sources.get(doi)
    if record is None:
        findings.append(dict(oa=identifier, status='source_pending_or_unavailable', doi=doi))
        continue
    raw = (out / 'originals' / record['source_file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == record['sha256']
    response = json.loads(raw)
    if response.get('status') != 'ok' or response.get('message-type') != 'work':
        findings.append(dict(oa=identifier, status='not_publisher_work_response'))
        continue
    message = response['message']
    if ndoi(message.get('DOI')) != doi:
        findings.append(dict(oa=identifier, status='wrong_source_doi'))
        continue
    proof = evidence(record, raw, message)
    if work.get('type') not in D.PRECISION_TYPES:
        if (work.get('type') == 'preprint' and message.get('type') in {'journal-article', 'proceedings-article'}
                and [norm_title(t) for t in message.get('title', [])] == [norm_title(work['title'])]):
            for row in group:
                hold(row, 'This exact publisher DOI is deposited as a published article, while the indexed native lead remains a preprint. A complete published source representation requires review; no automatic retyping is performed.', proof)
        findings.append(dict(oa=identifier, status='source_type_precision_route_not_requested'))
        continue
    field = next((key for key in ['published-online', 'published', 'published-print', 'issued'] if key in message), None)
    if field is None:
        findings.append(dict(oa=identifier, status='no_publication_date_field'))
        continue
    # With no electronic date, retain the most precise published/print/issued
    # statement. These must agree at their common precision.
    try:
        if field != 'published-online':
            dates = [(key, D.precise_date(message[key]['date-parts'])) for key in ['published', 'published-print', 'issued'] if key in message]
            if any(not (a.startswith(b) or b.startswith(a)) for _, a in dates for _, b in dates):
                for row in group:
                    hold(row, 'Publisher publication fields have different date intervals; selecting the proper edition/date authority requires primary review.', proof)
                findings.append(dict(oa=identifier, status='conflicting_publisher_dates', fields=dates))
                continue
            field, date = max(dates, key=lambda pair: len(pair[1]))
        else:
            date = D.precise_date(message[field]['date-parts'])
    except (ValueError, KeyError, TypeError) as error:
        for row in group:
            hold(row, 'Publisher publication date is incomplete or malformed and needs individual source review; no replacement date is invented.', proof)
        findings.append(dict(oa=identifier, status='publisher_date_needs_review', reason=str(error)))
        continue
    previous = work.get('publication_date') or str(work.get('publication_year') or '')
    if date[:4] != previous[:4] or date > today:
        for row in group:
            hold(row, f'Publisher publication date {date} conflicts with indexed {previous}; the same-year precision replay cannot adjudicate a year change or future publication.', proof)
        findings.append(dict(oa=identifier, status='held_year_change_or_future', indexed_date=previous, publisher_date=date))
        continue
    review = dict(decision='correct_publication_date', match=dict(oa=identifier, doi=doi),
                  title=work['title'], previous_date=previous, date=date, reviewed_by=worker, reviewed_on=today,
                  why='Exact publisher deposit replaces unsupported index date precision or confirms the same date. No creation/registration/acceptance date is used; ordinary appointment, identity, affiliation and edition gates still run.',
                  work_sha256=digest(work), source=dict(url=record['url'], sha256=record['sha256'], source_file=record['source_file'],
                  captured=record['captured'], http_status=200, format='crossref_publication_precision_json', date_field=field))
    destination = source_dir / record['source_file']
    if destination.exists():
        assert destination.read_bytes() == raw
    else:
        shutil.copy2(out / 'originals' / record['source_file'], destination)
    try:
        source_proof = D.publication_precision_original('mbzuai', review)
        names = _source_names(work)
        if len(names) != len(source_proof['ordered_byline']) or any(not Name([a]).match(b) for a, b in zip(names, source_proof['ordered_byline'])):
            raise ValueError('publisher_index_byline_disagreement')
    except (ValueError, KeyError, TypeError) as error:
        findings.append(dict(oa=identifier, status='source_binding_needs_review', reason=str(error)))
        if date != previous:
            for row in group:
                hold(row, 'Publisher date differs, but exact article/byline binding requires individual review: ' + str(error) + '.', proof)
        continue
    decisions.append(review)
    findings.append(dict(oa=identifier, status='date_replayed', previous_date=previous, date=date, precision=source_proof['precision'], changed=date != previous))

# Retain the complete primary-source class read separately from the independent
# audit. Unresolved combined PI affiliations are exact holds, not declarations
# that the person or the paper lacks a school connection.
affiliation = json.loads((out / 'affiliation-class-worker-review.json').read_text())
assert affiliation['independent'] is False
assert affiliation['source_collection_sha256'] == hashlib.sha256((out / 'affiliation-receipts.json').read_bytes()).hexdigest()
primary_sources = {r['source_number']: r for r in affiliation['source_reviews']}
for item in affiliation['claim_reviews']:
    if item['decision'] != 'hold_pending_individual_primary_mapping':
        continue
    row = next(r for r in by_work[item['oa']] if r['pi'] == item['pi'])
    proof = dict(url=item['oa'], sha256=item['work_sha256'],
                 quote=item['raw_affiliation'] or row['title'], source_kind='retained_indexed_work_json',
                 hash_basis='Canonical retained complete source-work JSON fingerprint, not an HTTP-body hash.')
    hold(row, item['why'], proof)

def primary_evidence(number):
    source = primary_sources[number]
    return dict(url=source['url'], sha256=source['sha256'], quote=source['header_quote'], source_kind='primary_pdf')


# A named printed counterexample requires an exact flag hold even while a
# broader source-backed uncertainty policy withholds unreviewed large maps.
nadi = next(r for r in rows if r['pi'] == 'Hanan Aldarmaki' and r['oa'] == 'https://openalex.org/W4416037633')
wrong_nadi = next(r for r in rows if r['pi'] == 'Muhammad Abdul-Mageed' and r['oa'] == nadi['oa'])
hold(wrong_nadi, 'The printed publisher header assigns this PI only lambda=UBC, while xi=MBZUAI belongs to other authors. Hold this DOI across index aliases pending a legitimate ordinary attribution route.', primary_evidence(44))
claims[wrong_nadi['pi'], wrong_nadi['oa']]['match'] = dict(doi=wrong_nadi['doi'])
if (nadi['pi'], nadi['oa']) not in claims:
    claims[nadi['pi'], nadi['oa']] = dict(id='mbzuai-r2-nadi-2025-school-flags', pi=nadi['pi'],
        match=dict(oa=nadi['oa'], doi=nadi['doi']), decision='hold_derived_school_flags', scope='derived_school_flags_only',
        why='The complete primary header gives Muhammad Abdul-Mageed only lambda=UBC while xi=MBZUAI belongs to other authors. The whole derived coauthor school list remains unknown until a complete primary mapping is accepted; Hanan own school authorship is supported.',
        reviewed_by=worker, reviewed_at=today, evidence=[primary_evidence(44)])
for row in rows:
    if row['pi'] == 'Timothy Baldwin' and row['oa'] == 'https://openalex.org/W7052981218':
        hold(row, 'The complete primary document explicitly labels itself a Dagstuhl seminar report. Research-paper genre requires separate review; no non-paper classification is invented.', primary_evidence(18))

# The two sampled published editions have already been independently read.
# Preserve those exact source findings and hold absent native publisher leads;
# never relabel an arXiv row as an admitted journal/proceedings edition.
old_audit = json.loads(Path(__file__).with_name('independent-review').joinpath('paper-round1.json').read_text())
publisher_path = out / 'publisher-publications-proposal.json'
publisher_doc = json.loads(publisher_path.read_text())
publisher_replay = json.loads((out / 'publisher-publications-replay.json').read_text())
assert publisher_replay['input_sha256'] == hashlib.sha256(publisher_path.read_bytes()).hexdigest()
publisher_targets = {row['pi']: row['key'] for row in publisher_replay['projected']}
for number in [10, 16]:
    case = old_audit['cases'][number - 1]
    row = next(r for r in rows if r['pi'] == case['native_row']['pi'] and r['oa'] == case['native_row']['oa'])
    source = next(s for s in case['primary_sources'] if ('isca-archive.org' in s['url'] if number == 10 else s['url'].endswith('2501.12344v2.pdf')))
    proof = dict(url=source['url'], sha256=source['sha256'], quote=case['own_PI_affiliation_primary_read'], source_kind='primary_pdf')
    key = row['pi'], row['oa']
    if key not in claims:
        claims[key] = dict(id='mbzuai-r2-printed-edition-' + str(number), pi=row['pi'],
            match=dict(oa=row['oa'], doi=row['doi']), decision='merge', into=dict(oa=publisher_targets[row['pi']]),
            why='The retained failed audit identified this exact printed published edition. Prefer its complete separately source-bound publisher record only after ordinary native eligibility checks; hold the source if that full target is absent. No metadata is reconstructed from an edition pointer.',
            reviewed_by=worker, reviewed_at=today, evidence=[proof])
    else:
        claims[key]['why'] += ' A separately source-bound printed publisher record is proposed; it cannot clear this other unresolved source issue.'

# A known published edition cannot be replaced by a preferred-source label.
# Bind complete owned DBLP bylines and original publisher metadata; ask native
# merge selection for that exact independently eligible DOI, holding a missing
# target rather than manufacturing its authorship or appointment.
edition_findings = []
for item in json.loads((out / 'edition-inventory.json').read_text()):
    row = next(r for r in by_work[item['oa']] if r['pi'] == item['pi'])
    pub = item['published'][0]
    identity_sources = bindings[row['pi']].get('dblp_identity_review', {}).get('evidence', [])
    normalize_pid = lambda value: str(value or '').replace('http://', 'https://').removesuffix('.xml').rstrip('/')
    owned_source = next((e for e in identity_sources if normalize_pid(e.get('url')) == normalize_pid(pub['pid']) and e.get('sha256')), None)
    assert owned_source is not None, (row['pi'], pub['pid'], 'retain the original owned profile before recording an edition hold')
    owned_proof = dict(url=owned_source['url'], sha256=owned_source['sha256'], quote=pub['record']['title'],
                       source_kind='retained_dblp_profile_xml', publication_key=pub['record']['key'],
                       publication_record_sha256=digest(pub['record']), quote_kind='literal_decoded_publication_title_field')
    pubs = []
    for pub in item['published']:
        record = pub['record']
        names = [re.sub(r'\s+\d{4}$', '', a[0]) for a in record.get('authors', [])]
        if len(names) == len(row['byline']) and all(Name([a]).match(b) for a, b in zip(names, row['byline'])):
            pubs.append(pub)
    dois = sorted({ndoi(value) for pub in pubs for value in pub['record'].get('dois', [])
                   if ndoi(value) and ndoi(value) != ndoi(row.get('doi'))})
    if not pubs or len(dois) != 1 or dois[0] not in sources:
        if (row['pi'], row['oa']) not in claims or claims[row['pi'], row['oa']]['decision'] != 'merge':
            hold(row, 'The owned bibliography identifies a possible published counterpart. Its exact complete edition/byline or stable publisher identifier still needs review; the preprint cannot silently substitute for a missing preferred published lead.', owned_proof)
        edition_findings.append(dict(pi=row['pi'], oa=row['oa'], status='published_edition_requires_individual_source_review', possible_dois=dois))
        continue
    record = sources[dois[0]]
    raw = (out / 'originals' / record['source_file']).read_bytes()
    message = json.loads(raw).get('message') or {}
    names = [' '.join([a.get('given') or '', a.get('family') or '']).strip() for a in message.get('author', [])]
    if (ndoi(message.get('DOI')) != dois[0] or len(names) != len(row['byline'])
            or not all(Name([a]).match(b) for a, b in zip(names, row['byline']))
            or [norm_title(t) for t in message.get('title', [])] != [norm_title(row['title'])]):
        if (row['pi'], row['oa']) not in claims or claims[row['pi'], row['oa']]['decision'] != 'merge':
            hold(row, 'The owned published counterpart and publisher deposit need an exact complete byline/edition reconciliation before this preprint lead is accepted.', owned_proof)
        edition_findings.append(dict(pi=row['pi'], oa=row['oa'], status='publisher_edition_binding_requires_review', possible_dois=dois))
        continue
    key = row['pi'], row['oa']
    proof = evidence(record, raw, message)
    if key not in claims:
        claims[key] = dict(id='mbzuai-r2-edition-' + hashlib.sha256((row['pi'] + row['oa']).encode()).hexdigest()[:16],
                           pi=row['pi'], match=dict(oa=row['oa'], doi=row['doi']), decision='merge', into=dict(doi=dois[0]),
                           why='Exact owned title and complete credited byline agree with the original publisher deposit. Prefer this separately eligible published DOI; if its full native record is absent, keep the source claim held. No target record or school affiliation is synthesized.',
                           reviewed_by=worker, reviewed_at=today, evidence=[proof],
                           owned_dblp=[dict(pid=p['pid'], key=p['record']['key'], record_sha256=digest(p['record'])) for p in pubs])
    edition_findings.append(dict(pi=row['pi'], oa=row['oa'], status='preferred_published_target_requested', doi=dois[0]))

date_doc = dict(version=1, school='mbzuai', decisions=decisions)
policy = dict(version=1, school='mbzuai', mode='hold_unmapped_large_collaboration_flags', scope='derived_school_flags_only',
              min_authorships=2, min_institution_ids=3,
              why='Direct reads of three distinct original author headers show combined provider institution strings assigning unrelated coauthors to MBZUAI. Unmapped records with at least two authors and three source institution IDs have uncertain derived school flags. This conservative class does not assert all flags false or certify smaller maps; PI-paper admission remains unchanged and complete accepted primary maps retain precedence.',
              reviewed_by=worker, reviewed_at=today, evidence=[primary_evidence(n) for n in [1, 4, 7]])
claim_doc = dict(version=1, school='mbzuai', decisions=list(claims.values()), derived_school_flags_policy=policy)
(out / 'publication-date-review-proposal.json').write_text(json.dumps(date_doc, ensure_ascii=False, indent=2) + '\n')
(out / 'paper-claim-review-proposal.json').write_text(json.dumps(claim_doc, ensure_ascii=False, indent=2) + '\n')
summary = dict(complete_publisher_class=complete, publisher_receipts=len(receipts), publisher_targets=len(targets),
               diagnostic_pilot=options.pilot, receipts_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
               date_reviews=len(decisions), date_statuses=dict(collections.Counter(r['status'] for r in findings)),
               claim_decisions=dict(collections.Counter(d['decision'] for d in claims.values())),
               edition_statuses=dict(collections.Counter(r['status'] for r in edition_findings)))
(out / 'repair-plan.json').write_text(json.dumps(dict(summary=summary, date_findings=findings, edition_findings=edition_findings), ensure_ascii=False, indent=2) + '\n')
if options.write:
    for name, doc in [('publication-date-review.json', date_doc), ('paper-claim-review.json', claim_doc),
                      ('publisher-publications.json', publisher_doc)]:
        destination = P.data_w(name, 'mbzuai')
        assert destination.resolve().is_relative_to(private)
        destination.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(summary), flush=True)
