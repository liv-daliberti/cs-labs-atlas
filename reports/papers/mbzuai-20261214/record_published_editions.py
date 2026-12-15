"""Replay the two already independently read missing publisher editions.

Only original retained bytes and literal facts are serialized. This does not
accept the rebuilt corpus or replace its required fresh independent sample.
"""
import collections
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path
from types import SimpleNamespace

import atlas_paths as P
import lab_websites as W
from pihier import primary_publications as R

out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
originals = out / 'edition-originals'
originals.mkdir(exist_ok=True)
pis = json.loads(P.data('pis.json', 'mbzuai').read_text())
by_pi = {p['pi']: p for p in pis}
audit = json.loads(Path(__file__).with_name('independent-review').joinpath('paper-round1.json').read_text())
ctx = SimpleNamespace(school='mbzuai', here=P.CODE, pid0=by_pi, n=collections.Counter())
cache = {}


def retained_faculty(pi):
    for listing in reversed(by_pi[pi]['listings']):
        sha = listing['sha256']
        for path in W.capture_stores('mbzuai'):
            if not path.is_file():
                continue
            with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
                db.row_factory = sqlite3.Row
                for table, column in [('captures', 'content'), ('live', 'raw_zlib')]:
                    if not db.execute("select 1 from sqlite_master where type='table' and name=?", (table,)).fetchone():
                        continue
                    for row in db.execute('select * from ' + table + ' where sha256=? and status=200', (sha,)):
                        links = {W.normalized_link(row[key]) for key in ['url', 'capture_url', 'final_url'] if key in row.keys() and row[key]}
                        if W.normalized_link(listing['url']) not in links:
                            continue
                        raw = row[column]
                        try:
                            raw = zlib.decompress(raw)
                        except zlib.error:
                            pass
                        assert hashlib.sha256(raw).hexdigest() == sha
                        (originals / (sha + '.http-body')).write_bytes(raw)
                        source = dict(url=listing['url'], sha256=sha, source_file=str(originals / (sha + '.http-body')), format='html')
                        quote = R.normalize(listing['quote'])
                        if quote in R.capture(source, cache) and re.search(r'professor', quote, re.I):
                            return source, quote
    raise ValueError('No visibly named retained faculty-role original: ' + pi)


def original(number, expected):
    case = audit['cases'][number - 1]
    source = next(s for s in case['primary_sources'] if s['sha256'] == expected)
    raw = Path(source['local_original']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == expected and raw.startswith(b'%PDF')
    path = originals / (expected + '.pdf')
    path.write_bytes(raw)
    record = dict(url=source['url'], sha256=expected, source_file=str(path), format='pdf')
    return record, R.capture(record, cache)


reviews = []
hanan, text = original(10, 'ad08b9db7a905c1fa44b43fc6b8ce747ab768236f2505160babc800aa6244d34')
title = 'Aligning Stuttered-Speech Research with End-User Needs: Scoping Review, Survey, and Guidelines'
byline = ['Hawau Olamide Toyin', 'Mutiah Apampa', 'Toluwani Aremu', 'Humaid Alblooshi',
          'Ana Rita Valente', 'Gonçalo Leal', 'Zhengjun Yue', 'Zeerak Talat', 'Hanan Aldarmaki']
header = 'Interspeech 2026 27 September - 1 October 2026, Sydney, Australia'
front = text[:text.index('Abstract')].strip()
faculty, faculty_quote = retained_faculty('Hanan Aldarmaki')
review = dict(id='mbzuai-r2-aldarmaki-interspeech-2026', pi='Hanan Aldarmaki', decision='reviewed_primary_publication',
    reviewed_by=os.environ.get('ATLAS_SESSION', 'codex-brown-stage4-20261214'), reviewed_on='2026-12-14',
    why='Exact published proceedings original already read by the retained independent paper audit. Complete printed byline and own marker 1 match the same source; a proceedings year is not promoted to a publication day.',
    publication=dict(title=title, title_quote=title, year=2026, date='2026', type='conference-paper',
        publication_quote=header, publication_date_basis='printed_proceedings_year', printed_header_bbox=[50, 28, 350, 62],
        kind_quote='Interspeech 2026', venue='Interspeech 2026', venue_quote='Interspeech 2026',
        doi='10.21437/Interspeech.2026-1704', identifier_quote='10.21437/Interspeech.2026-1704',
        byline=byline, byline_quote=front, complete_credited_byline=True, source=hanan),
    ownership=dict(name='Hanan Aldarmaki', basis='literal_faculty_and_primary_authorship', source=faculty, quote=faculty_quote),
    school_authorship=dict(name='Hanan Aldarmaki', affiliation='MBZUAI, UAE', source=hanan, quote=front,
        assignment='printed_affiliation_marker', marker_review=dict(page=0, marker='1', name_bbox=[408, 142, 512, 159],
        affiliation_bbox=[103, 166, 188, 183], name_quote='Hanan Aldarmaki ID 1', affiliation_quote='1MBZUAI, UAE')),
    retained_independent_source_review=dict(path='reports/papers/mbzuai-20261214/independent-review/paper-round1.json', sample_number=10))
hanan_row = R.project(ctx, review, cache)
reviews.append(review)

cycle, text = original(16, '5386651b77ba1fce954d065de8efbaf34992f2cd243ebf21e3f45fc6aa31b85a')
title = 'CYCle: Choosing Your Collaborators Wisely to Enhance Collaborative Fairness in Decentralized Learning'
front = text[:text.index('Abstract')].strip()
block = front[front.index('Karthik Nandakumar'):front.index('Reviewed on OpenReview:')].strip()
forum = re.search(r'Reviewed on OpenReview:\s*(.*)$', front)[1]
assert re.sub(r'\s+', '', forum) == 'https://openreview.net/forum?id=ygqNiLQqfH'
faculty, faculty_quote = retained_faculty('Karthik Nandakumar')
review = dict(id='mbzuai-r2-nandakumar-tmlr-2025', pi='Karthik Nandakumar', decision='reviewed_primary_publication',
    reviewed_by=os.environ.get('ATLAS_SESSION', 'codex-brown-stage4-20261214'), reviewed_on='2026-12-14',
    why='Author-posted published v2 already read by the retained independent paper audit. The leading journal statement says August 2025; the later arXiv revision date is not publication. Literal forum identity is used without a fabricated DOI or an OpenReview request.',
    publication=dict(title=title, title_quote=title, year=2025, date='2025-08', type='article',
        publication_quote='Published in Transactions on Machine Learning Research (08/2025)',
        publication_date_basis='printed_journal_publication_statement',
        kind_quote='Published in Transactions on Machine Learning Research (08/2025)',
        venue='Transactions on Machine Learning Research', venue_quote='Transactions on Machine Learning Research',
        doi=None, publisher_url_identifier='https://openreview.net/forum?id=ygqNiLQqfH', identifier_quote=forum,
        byline=['Nurbek Tastan', 'Samuel Horváth', 'Karthik Nandakumar'], byline_quote=front,
        complete_credited_byline=True, source=cycle),
    ownership=dict(name='Karthik Nandakumar', basis='literal_faculty_and_primary_authorship', source=faculty, quote=faculty_quote),
    school_authorship=dict(name='Karthik Nandakumar', affiliation='Mohamed bin Zayed University of Artificial Intelligence (MBZUAI)',
        source=cycle, quote=block, assignment='individual_author_block'),
    retained_independent_source_review=dict(path='reports/papers/mbzuai-20261214/independent-review/paper-round1.json', sample_number=16))
cycle_row = R.project(ctx, review, cache)
reviews.append(review)
doc = dict(version=1, school='mbzuai', publications=reviews)
(out / 'publisher-publications-proposal.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
(out / 'publisher-publications-replay.json').write_text(json.dumps(dict(worker_only=True, independent_population_acceptance=False,
    retained_prior_independent_sources=True, projected=[hanan_row, cycle_row], input_sha256=hashlib.sha256((out / 'publisher-publications-proposal.json').read_bytes()).hexdigest()), ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(projected=[dict(pi=r['pi'], key=r['key'], date=r['date'], doi=r['doi']) for r in [hanan_row, cycle_row]])), flush=True)
