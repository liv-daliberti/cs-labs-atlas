"""Replay reviewed primary publication dates without altering indexed records.

The exact work, DOI, title, former date and original article metadata must agree.
This supplies a date to the ordinary appointment check; it grants no authorship,
identity, affiliation, genre or appointment exception.
"""
import datetime
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlsplit

import atlas_paths as P
from .common import ndoi, norm_title
from .source_metadata import digest as fingerprint, _source_names
from .names import Name

MAX_BYTES = 24 << 20
PRECISION_TYPES = {'article', 'conference-paper', 'book-chapter', 'review', 'data-paper'}


def precise_date(parts):
    """Keep the publisher's year/month/day precision, without padding a date."""
    if (not isinstance(parts, list) or len(parts) != 1 or not isinstance(parts[0], list)
            or not 1 <= len(parts[0]) <= 3 or any(type(v) is not int for v in parts[0])):
        raise ValueError('invalid_publication_date_precision')
    values = parts[0]
    datetime.date(*(values + [1] * (3 - len(values))))
    return '-'.join(str(v).zfill(4 if i == 0 else 2) for i, v in enumerate(values))


def publication_precision_original(school, review):
    """Replay an exact same-year publisher deposit, retaining its real precision.

    Creation, registration, indexing and acceptance dates are never authorities.
    The complete immutable indexed work is checked separately at selection time.
    """
    source = review['source']
    sha = source['sha256']
    url = urlsplit(source['url'])
    if (source.get('http_status') != 200 or source.get('format') != 'crossref_publication_precision_json'
            or not re.fullmatch('[0-9a-f]{64}', str(sha))
            or source.get('source_file') != sha + '.json'
            or url.scheme != 'https' or url.netloc != 'api.crossref.org' or url.query or url.fragment
            or unquote(url.path).casefold() != '/works/' + ndoi(review['match']['doi'])):
        raise ValueError('invalid_publication_precision_source')
    datetime.datetime.fromisoformat(source['captured'])
    path = P.store(school) / 'metadata/publication-date-sources' / source['source_file']
    if not path.is_file() or path.stat().st_size > 2 << 20:
        raise ValueError('missing_publication_precision_original')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('publication_precision_original_changed')
    response = json.loads(raw)
    if response.get('status') != 'ok' or response.get('message-type') != 'work':
        raise ValueError('not_crossref_work_response')
    work = response['message']
    if (work.get('type') not in {'journal-article', 'proceedings-article', 'book-chapter'}
            or ndoi(work.get('DOI')) != ndoi(review['match']['doi'])
            or [norm_title(t) for t in work.get('title', [])] != [norm_title(review['title'])]):
        raise ValueError('publication_precision_wrong_article')
    field = source.get('date_field')
    if field not in {'published-online', 'published-print', 'published', 'issued'}:
        raise ValueError('not_publication_date_field')
    date = precise_date(work[field]['date-parts'])
    if date != review['date'] or date[:4] != review['previous_date'][:4]:
        raise ValueError('publication_precision_date_not_attested')
    # If an electronic publication date exists, the issue/print date cannot
    # replace it. Choosing between genuinely different editions is separate work.
    if 'published-online' in work and field != 'published-online':
        raise ValueError('publication_precision_ignores_online_date')
    authors = work.get('author') or []
    names = [' '.join((a.get('given', ''), a.get('family', ''))).strip() for a in authors]
    if not names or any(len(n.split()) < 2 for n in names):
        raise ValueError('publication_precision_incomplete_author_names')
    if not re.fullmatch('[0-9a-f]{64}', str(review.get('work_sha256'))):
        raise ValueError('publication_precision_needs_complete_preimage')
    return dict(url=source['url'], sha256=sha, source_file=source['source_file'],
                captured=source['captured'], field='message/' + field + '/date-parts',
                ordered_byline=names, precision={4: 'year', 7: 'month', 10: 'day'}[len(date)])


def text(node):
    return ' '.join(' '.join(node.itertext()).split()) if node is not None else ''


def normalized(value):
    return ' '.join(str(value or '').split()).casefold()


def original(school, review):
    source = review['source']
    digest = source['sha256']
    if (source.get('http_status') != 200 or source.get('format') != 'jats_xml'
            or not re.fullmatch('[0-9a-f]{64}', digest)
            or source.get('source_file') != digest + '.xml'
            or urlsplit(source.get('url', '')).scheme != 'https'):
        raise ValueError('invalid_publication_date_source')
    datetime.datetime.fromisoformat(source['captured'])
    path = P.store(school) / 'metadata/publication-date-sources' / source['source_file']
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('missing_publication_date_original')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest or b'<!ENTITY' in raw.upper():
        raise ValueError('invalid_publication_date_original')
    root = ET.fromstring(raw)
    for node in root.iter():
        node.tag = node.tag.rsplit('}', 1)[-1]
    if root.tag != 'article':
        raise ValueError('publication_date_not_an_original_article')
    meta = root.find('./front/article-meta')
    if meta is None:
        raise ValueError('publication_date_article_metadata_missing')
    dois = {ndoi(text(n)) for n in meta.findall('article-id') if n.get('pub-id-type') == 'doi'}
    title = text(meta.find('./title-group/article-title'))
    if dois != {ndoi(review['match']['doi'])} or normalized(title) != normalized(review['title']):
        raise ValueError('publication_date_wrong_article')
    dates = set()
    for node in meta.findall('pub-date'):
        # History/acceptance, collection, issue-print and migration dates do not
        # substitute for an explicit electronic publication date.
        electronic = (node.get('pub-type') == 'epub' or
                      (node.get('publication-format') == 'electronic' and node.get('date-type') == 'pub'))
        if electronic:
            try:
                dates.add(datetime.date(*(int(text(node.find(k))) for k in ('year', 'month', 'day'))).isoformat())
            except (TypeError, ValueError) as error:
                raise ValueError('publication_date_not_day_precise') from error
    if dates != {review['date']}:
        raise ValueError('publication_date_not_attested')
    return dict(url=source['url'], sha256=digest, source_file=source['source_file'],
                captured=source['captured'], field='front/article-meta/pub-date[epub]')


def deposited_original(school, review):
    """A reviewed DOI creation-date error needs the original publisher deposit.

    This distinct route permits a different year only with a second, owned DBLP
    edition checked at selection time. The older JATS same-year rule is intact.
    """
    source = review['source']
    sha = source['sha256']
    url = urlsplit(source['url'])
    if (source.get('http_status') != 200 or source.get('format') != 'crossref_work_json'
            or not re.fullmatch('[0-9a-f]{64}', str(sha))
            or source.get('source_file') != sha + '.json'
            or url.scheme != 'https' or url.netloc != 'api.crossref.org' or url.query or url.fragment
            or unquote(url.path).casefold() != '/works/' + ndoi(review['match']['doi'])):
        raise ValueError('invalid_publisher_deposit_source')
    datetime.datetime.fromisoformat(source['captured'])
    if (not review.get('pi') or not review.get('independent_reviewer')
            or review['independent_reviewer'] == review['reviewed_by']):
        raise ValueError('publisher_deposit_needs_independent_review')
    path = P.store(school) / 'metadata/publication-date-sources' / source['source_file']
    if not path.is_file() or path.stat().st_size > 2 << 20:
        raise ValueError('missing_publisher_deposit_original')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('publisher_deposit_original_changed')
    response = json.loads(raw)
    if response.get('status') != 'ok' or response.get('message-type') != 'work':
        raise ValueError('not_crossref_work_response')
    work = response['message']
    if (work.get('type') != 'journal-article' or ndoi(work.get('DOI')) != ndoi(review['match']['doi'])
            or [normalized(t) for t in work.get('title', [])] != [normalized(review['title'])]):
        raise ValueError('publisher_deposit_wrong_article')
    parts = work['published-online']['date-parts']
    if (not isinstance(parts, list) or len(parts) != 1 or len(parts[0]) != 3
            or any(type(v) is not int for v in parts[0])):
        raise ValueError('publisher_deposit_not_day_precise')
    if datetime.date(*parts[0]).isoformat() != review['date']:
        raise ValueError('publisher_deposit_date_not_attested')
    created = datetime.datetime.fromisoformat(work['created']['date-time'].replace('Z', '+00:00'))
    if created.date().isoformat() != review['previous_date'] or review['date'] <= review['previous_date']:
        raise ValueError('publisher_deposit_not_creation_date_error')
    names = [' '.join((a.get('given', ''), a.get('family', ''))).strip() for a in work['author']]
    if not names or any(len(n.split()) < 2 for n in names):
        raise ValueError('publisher_deposit_incomplete_author_names')
    return dict(url=source['url'], sha256=sha, source_file=source['source_file'],
                captured=source['captured'], field='message/published-online/date-parts',
                ordered_byline=names)


def deposited_edition(ctx, work, review):
    """Bind the unchanged indexed work and its owner's independently dated edition."""
    owned = review['owned_dblp']
    p = ctx.pid0.get(review['pi']) or {}
    if p.get('identityHold') or owned['pid'] not in p.get('dblp', []):
        raise ValueError('publisher_deposit_without_owned_identity')
    records = ctx.dblp_persons.get('persons', {}).get(owned['pid'], {}).get('pubs', [])
    records = [r for r in records if r.get('key') == owned['key']]
    if (len(records) != 1 or fingerprint(records[0]) != owned['record_sha256']
            or fingerprint(work) != review['work_sha256']):
        raise ValueError('publisher_deposit_edition_preimage_changed')
    record = records[0]
    names = review['proof']['ordered_byline']
    if not any(Name(p.get('names') or [review['pi']]).match(n) for n in names):
        raise ValueError('publisher_deposit_pi_not_credited')
    indexed_names = _source_names(work)
    dblp_names = [re.sub(r'\s+\d{4}$', '', a[0]) for a in record.get('authors', [])]
    if (record.get('type') != 'article' or record.get('year') != int(review['date'][:4])
            or normalized(record.get('title', '').rstrip('.')) != normalized(review['title'].rstrip('.'))
            or ndoi(work.get('doi')) not in {ndoi(d) for d in record.get('dois', [])}
            or [normalized(n) for n in names] != [normalized(n) for n in indexed_names]
            or [normalized(n) for n in names] != [normalized(n) for n in dblp_names]):
        raise ValueError('publisher_deposit_edition_mismatch')


def prepare(ctx):
    if hasattr(ctx, '_publication_date_reviews'):
        return ctx._publication_date_reviews
    path = P.data('publication-date-review.json', ctx.school, root=ctx.here)
    reviews = {}
    if path.exists():
        if path.stat().st_size > 5 << 20:
            raise ValueError('publication_date_review_too_large')
        doc = json.loads(path.read_text())
        if doc.get('version') != 1 or doc.get('school') != ctx.school or not isinstance(doc.get('decisions'), list):
            raise ValueError('invalid_publication_date_review')
        for decision in doc['decisions']:
            if (decision.get('decision') != 'correct_publication_date' or not decision.get('reviewed_by')
                    or not decision.get('why') or set(decision.get('match', {})) != {'oa', 'doi'}):
                raise ValueError('unreviewed_publication_date')
            datetime.date.fromisoformat(decision['reviewed_on'])
            precision = (decision.get('source') or {}).get('format') == 'crossref_publication_precision_json'
            for field in ('date', 'previous_date'):
                if precision:
                    value = decision[field]
                    if not isinstance(value, str) or not re.fullmatch(r'\d{4}(?:-\d{2}){0,2}', value):
                        raise ValueError('invalid_reviewed_publication_date')
                    precise_date([[int(v) for v in value.split('-')]])
                else:
                    datetime.date.fromisoformat(decision[field])
            deposit = (decision.get('source') or {}).get('format') == 'crossref_work_json'
            if not deposit and decision['date'][:4] != decision['previous_date'][:4]:
                raise ValueError('publication_date_year_change_requires_review')
            if decision['date'] > datetime.date.today().isoformat():
                raise ValueError('future_publication_date')
            key = decision['match']['oa']
            if not re.fullmatch(r'https://openalex.org/W\d+', key) or key in reviews:
                raise ValueError('duplicate_or_invalid_publication_date_selector')
            replay = publication_precision_original if precision else deposited_original if deposit else original
            reviews[key] = dict(decision, proof=replay(ctx.school, decision))
    ctx._publication_date_reviews = reviews
    return reviews


def select(ctx, work):
    """Return a corrected date/proof only for the unchanged exact indexed work."""
    review = prepare(ctx).get(work.get('id'))
    if review is None:
        return None
    deposit = review['source'].get('format') == 'crossref_work_json'
    precision = review['source'].get('format') == 'crossref_publication_precision_json'
    expected_year = review['previous_date'][:4] if deposit else review['date'][:4]
    eligible_type = work.get('type') in PRECISION_TYPES if precision else work.get('type') == 'article'
    if (not eligible_type or work.get('publication_year') != int(expected_year)
            or ndoi(work.get('doi')) != ndoi(review['match']['doi'])
            or normalized(work.get('title')) != normalized(review['title'])
            or work.get('publication_date') != review['previous_date']):
        raise ValueError('publication_date_indexed_record_changed')
    if deposit:
        deposited_edition(ctx, work, review)
    if precision:
        source_names = _source_names(work)
        names = review['proof']['ordered_byline']
        if (fingerprint(work) != review['work_sha256'] or len(source_names) != len(names)
                or any(not Name([a]).match(b) for a, b in zip(source_names, names))):
            raise ValueError('publication_precision_source_preimage_or_byline_changed')
        return review['date'], dict(kind='reviewed_publisher_publication_precision',
                                   oa_date=review['previous_date'], source=review['proof'],
                                   reviewed_by=review['reviewed_by'], reviewed_on=review['reviewed_on'],
                                   work_sha256=review['work_sha256'])
    provenance = dict(kind='reviewed_publisher_publication_date',
                      oa_date=review['previous_date'], source=review['proof'],
                      reviewed_by=review['reviewed_by'], reviewed_on=review['reviewed_on'])
    if deposit:
        provenance.update(pi=review['pi'], independent_reviewer=review['independent_reviewer'],
                          owned_dblp=review['owned_dblp'], work_sha256=review['work_sha256'])
    return review['date'], provenance
