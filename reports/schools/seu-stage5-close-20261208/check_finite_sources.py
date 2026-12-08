"""Recheck proposed finite citations against original HTML and compressed sweep pages.

This checks source consistency only. Its receipt does not sign a human review,
grant an identity, or admit any paper.
"""
import argparse
import collections
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace
import zlib

from bs4 import BeautifulSoup

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import school_config as S
from pihier.common import norm_title
from pihier.identity import owned_work_byline_candidates, owned_work_credit_index


def digest(body):
    return hashlib.sha256(body).hexdigest()


def norm(value):
    return ''.join(str(value or '').split())


def check(packet, output):
    assert not output.exists()
    data = json.loads(packet.read_text())
    if 'proposals' in data:
        proposals = data['proposals']
    elif 'person' in data and 'publications' in data:
        proposals = [data]
    else:
        proposals = [dict(person=person, publications=row['pi_publication_list_additions']) for person, row in data.items()]
    originals, pages, checks = {}, {}, []
    with sqlite3.connect(P.data('openalex-sweep.sqlite', 'seu').resolve().as_uri() + '?mode=ro', uri=True) as db:
        for proposal in proposals:
            for credit in proposal['publications']:
                path = Path(credit['original_source_file'])
                if path not in originals:
                    body = path.read_bytes()
                    soup = BeautifulSoup(body, 'html.parser')
                    for tag in soup(['script', 'style']):
                        tag.decompose()
                    originals[path] = (digest(body), soup.get_text(' ', strip=True))
                sha, text = originals[path]
                assert sha == credit['sha256'], path
                assert norm(credit['quote']) in norm(text), (proposal['person'], 'literal citation', credit['title'])
                dated_text = re.sub(r'https?://\S+|10\.\d{4,9}/\S+', '', credit['quote'])
                literal_years = {int(y) for y in re.findall(r'(?<!\d)\d{4}(?!\d)', dated_text)}
                source_year = credit.get('source_year', credit['year'])
                assert source_year in literal_years, (proposal['person'], 'Source year is not a written date outside DOI/URL', credit['title'])
                page = credit.get('indexed_original_page') or credit['source_page']
                key = (page['year'], page['page'])
                if key not in pages:
                    rows = db.execute('SELECT body FROM pages WHERE year=? AND page=?', key).fetchall()
                    assert len(rows) == 1, key
                    compressed = rows[0][0]
                    pages[key] = (digest(compressed), {r['id']: r for r in json.loads(zlib.decompress(compressed))})
                page_sha, works = pages[key]
                assert page_sha == page['compressed_sha256'], key
                work = works[credit['indexed_work_id']]
                assert norm_title(credit['title']) and norm_title(credit['title']) == norm_title(work.get('title') or work.get('display_name'))
                assert credit['year'] == source_year == credit.get('indexed_year', credit['year']) == work['publication_year']
                if credit.get('raw_person_byline'):
                    raw_person = credit['raw_person_byline']
                    claimed = raw_person.get('raw_name') or raw_person['raw_author_name']
                else:
                    assert len(credit['indexed_full_byline_credit']) == 1
                    claimed = credit['indexed_full_byline_credit'][0]['raw_author_name']
                authors = [a for a in work['authorships'] if a.get('raw_author_name') == claimed]
                assert len(authors) == 1, (proposal['person'], claimed, len(authors))
                author = authors[0]
                affiliations = author.get('raw_affiliation_strings') or [a.get('raw_affiliation_string', '') for a in author.get('affiliations') or []]
                assert any(S.aff_rx('seu').search(a) for a in affiliations), (proposal['person'], affiliations)
                name = proposal['person']
                review = dict(decision='owned_per_work_only', reviewed_by='mechanical_consistency_probe', reviewed_on='2026-12-08',
                              evidence=[dict(url=credit['url'], sha256=sha, quote=credit['quote'])])
                ctx = SimpleNamespace(ov={name: dict(source_owned_publication_review=review)},
                                      pid0={name: dict(identityHold=False)}, n=collections.Counter())
                ctx.owned_work_credits = owned_work_credit_index(ctx, {name: [credit]})
                selected = owned_work_byline_candidates(ctx, work)
                assert len(selected) == 1 and next(iter(selected.values())) == {name}, (name, 'Stock credited-name ingress is absent or ambiguous', credit['title'])
                assert work['authorships'][next(iter(selected))].get('raw_author_name') == claimed
                checks.append(dict(person=proposal['person'], title=credit['title'], year=credit['year'],
                                   source=str(path), source_sha256=sha, literal_quote=credit['quote'],
                                   raw_work=work['id'], raw_author_name=claimed, derived_display_name=(author.get('author') or {}).get('display_name'),
                                   raw_affiliations=affiliations, compressed_page_sha256=page_sha, stock_credited_byline_ingress_pass=True))
    output.write_text(json.dumps(dict(checked_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                     packet=str(packet), packet_sha256=digest(packet.read_bytes()),
                                     source_consistency_pass=True, human_review_signed=False,
                                     original_sources=len(originals), original_pages=len(pages), citations=checks), ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(source_consistency_pass=True, people=len(proposals), citations=len(checks), originals=len(originals))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    check(args.packet, args.output)
