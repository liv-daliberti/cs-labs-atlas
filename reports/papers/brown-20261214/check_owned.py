"""Propose four identity bridges from original owned pages and snapshot works.

This collects evidence only. It does not write identity decisions or admit papers.
"""
import hashlib
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import oa_snapshot
from lab_websites import capture_body_view
from pihier.common import norm_title, ndoi

SEEDS = {
    'Karianne Bergen': ('A5033276810', 'https://www.kariannebergen.com/', 'be7e460c3c0c651157aee22886c00a0b69590736de8511b76c00381293362e3d'),
    'Nora Ayanian': ('A5002752114', 'http://act.cs.brown.edu/publications.html', '4720eb4a9f319cc156d33854a98890cde677f58856cf3f10992cccab10898a05'),
    'Randall Balestriero': ('A5047293370', 'https://randallbalestriero.github.io', '7bb6f86c83402e4e68c84880fe67313f0448a94e7429c3977df9c1904700504a'),
    'Serena Booth': ('A5084731369', 'https://slbooth.com/', '393e4afd2ea49f8ab83d5a1f3451bf95ad0eccaab243b10a42cbc4fc1d1aadfd'),
}


def owned_bytes(sha):
    for name in ['school-captures.sqlite', 'labpage-audit-captures.sqlite']:
        con = sqlite3.connect(P.data(name, 'brown').as_uri() + '?mode=ro', uri=True)
        try:
            if name == 'school-captures.sqlite':
                row = con.execute('select raw_zlib,fetched_at from live where sha256=? and status=200', (sha,)).fetchone()
            else:
                row = con.execute('select content,fetched_at from captures where sha256=? and status=200', (sha,)).fetchone()
            if row:
                try:
                    raw = zlib.decompress(row[0])
                except zlib.error:
                    raw = row[0]
                assert hashlib.sha256(raw).hexdigest() == sha, 'Owned source preimage mismatch'
                return capture_body_view(raw), row[1]
        finally:
            con.close()
    raise ValueError('Missing owned source ' + sha)


out = Path(os.environ['BROWN_REPORT'])
results = {}
records = {}
for name, (aid, url, sha) in SEEDS.items():
    raw, observed = owned_bytes(sha)
    soup = BeautifulSoup(raw, 'html.parser')
    text = ' '.join(soup.stripped_strings)
    flat = norm_title(text)
    dois = {ndoi(a['href']) for a in soup.find_all('a', href=True) if re.search(r'https?://(?:dx\.)?doi\.org/', a['href'])}
    matches = []
    for work in oa_snapshot.works_by_author(aid):
        title = work.get('title') or work.get('display_name') or ''
        key = norm_title(title)
        if not ((len(key) >= 25 and key in flat) or (work.get('doi') and ndoi(work['doi']) in dois)):
            continue
        authors = [a for a in work.get('authorships') or [] if (a.get('author') or {}).get('id') == 'https://openalex.org/' + aid]
        if not authors:
            continue
        body = json.dumps(work, sort_keys=True, ensure_ascii=False).encode()
        digest = hashlib.sha256(body).hexdigest()
        records[work['id']] = work
        matches.append(dict(work=work['id'], title=title, doi=work.get('doi'), year=work.get('publication_year'),
                            sha256=digest, hash_scope='canonical JSON of retained snapshot work', authorships=authors,
                            match='owned DOI link' if work.get('doi') and ndoi(work['doi']) in dois else 'owned title'))
    results[name] = dict(author='https://openalex.org/' + aid, source=dict(url=url, sha256=sha, observed=observed),
                         matches=matches, status='proposed' if len({m['work'] for m in matches}) >= 2 else 'insufficient_owned_matches')
    print(name, results[name]['status'], [(m['title'], m['year'], [a.get('raw_author_name') for a in m['authorships']]) for m in matches], flush=True)
(out / 'owned-identity-proposals.json').write_text(json.dumps(results, indent=2, ensure_ascii=False) + '\n')
import gzip
with gzip.open(out / 'owned-identity-snapshot-records.json.gz', 'wt') as stream:
    json.dump(records, stream, ensure_ascii=False)
