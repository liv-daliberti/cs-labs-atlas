"""Restartable, bounded recovery of the frozen first fifty CV-gap labs.

Collects evidence into a private batch database; never waives native admission.
The local metadata pass precedes any network lookup. Each source observation and
candidate disposition is retained, including namesakes and other-school works.
"""
import argparse
import collections
import html
import json
import re
import sqlite3
import zlib

import atlas_paths as P
from pihier.common import AFF, INST, NOT_PAPERS, norm_title, ndoi, school_scope_work
from pihier.names import Name
from pihier.papers import _authorship_school_via
from pihier.periods import contains

BASE = P.ROOT / 'reports/labs/cv-gaps-20261207'
OUT = BASE / 'first50-recovery'


def packets():
    return json.loads((BASE / 'first50/packets-current.json').read_text())


def database():
    OUT.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(OUT / 'recovery.sqlite', timeout=120)
    c.executescript('''
        create table if not exists works(school text, id text, doi text, title text, body blob,
          primary key(school,id));
        create index if not exists work_doi on works(school,doi);
        create index if not exists work_title on works(school,title);
        create table if not exists indexed(path text primary key, size int, mtime real, works int);
        create table if not exists references_(rank int, key text, body text, primary key(rank,key));
        create table if not exists source_entries(rank int, url text, sha256 text, entry text,
          primary key(rank,url,entry));
        create table if not exists source_reads(rank int, url text, sha256 text, status text, detail text,
          primary key(rank,url));
        create table if not exists outcomes(rank int, key text, status text, body text,
          primary key(rank,key));
        create table if not exists requests(url text primary key, status int, body blob, at text);
    ''')
    return c


def load_refs(c):
    for p in packets():
        for r in p['shortlist']['candidates']:
            key = r.get('key') or 'title:' + norm_title(r['title'])
            c.execute('insert or replace into references_ values(?,?,?)', (p['rank'], key, json.dumps(r, ensure_ascii=False)))
    c.commit()


def cached_works(path, kind):
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as src:
        for (body,) in src.execute('select body from ' + ('pages' if kind == 'sweep' else 'works')):
            value = json.loads(zlib.decompress(body))
            yield from value if isinstance(value, list) else [value]


def index(c):
    """Retain only matching references and selected PI name candidates, not entire caches."""
    load_refs(c)
    schools = collections.defaultdict(list)
    for p in packets():
        schools[p['school']].append(p)
    for school, labs in schools.items():
        dois = {ndoi(r.get('doi')) for p in labs for r in p['shortlist']['candidates']} - {''}
        titles = {norm_title(r['title']) for p in labs for r in p['shortlist']['candidates']}
        names = [Name(p['pi_record']['names']) for p in labs]
        for filename, kind in [('openalex-sweep.sqlite', 'sweep'), ('pi-works.sqlite', 'works')]:
            path = P.data(filename, school)
            if not path.exists():
                continue
            stat = path.stat()
            old = c.execute('select size,mtime from indexed where path=?', (str(path),)).fetchone()
            if old == (stat.st_size, stat.st_mtime):
                continue
            kept = 0
            for w in cached_works(path, kind):
                if not 2016 <= int(w.get('publication_year') or 0) <= 2026:
                    continue
                doi, title = ndoi(w.get('doi')), norm_title(w.get('title'))
                hit = doi in dois or title in titles
                if not hit:
                    hit = any(nm.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')
                              for a in w.get('authorships') or [] for nm in names)
                if hit:
                    c.execute('insert or replace into works values(?,?,?,?,?)',
                              (school, w['id'], doi, title, zlib.compress(json.dumps(w).encode())))
                    kept += 1
            c.execute('insert or replace into indexed values(?,?,?,?)', (str(path), stat.st_size, stat.st_mtime, kept))
            c.commit()
            print(json.dumps(dict(school=school, source=filename, cached_matches=kept)), flush=True)


def appointment(p, year):
    return any(contains(q['start'], q['end'], str(year), q.get('asof') or '2026-12-07') == 'supported'
               for q in p.get('periods') or []) or any(q['year'] == year for q in p.get('listings') or [])


def match_works(c, school, r):
    doi, title = ndoi(r.get('doi')), norm_title(r.get('title'))
    rows = c.execute('select body from works where school=? and ((doi<>? and doi=?) or title=?)',
                     (school, '', doi, title)).fetchall()
    return [json.loads(zlib.decompress(row[0])) for row in rows]


def analyze(c):
    reviews = {r['rank']: r for r in json.loads((BASE / 'first50/reviews.json').read_text())}
    report = []
    for p in packets():
        rank, school, pi = p['rank'], p['school'], p['pi']
        own = p['pi_record']; nm = Name(own['names'])
        counts = collections.Counter()
        for key, body in c.execute('select key,body from references_ where rank=?', (rank,)).fetchall():
            r = json.loads(body)
            ws = match_works(c, school, r)
            observations = []
            for w in ws:
                scoped = school_scope_work(w, school)
                matches = [a for a in scoped.get('authorships') or []
                           if nm.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
                ties = [via for a in matches for via in _authorship_school_via(scoped, a, 'https://openalex.org/' + INST[school], re.compile(AFF[school], re.I), school=school)]
                observations.append(dict(id=w['id'], doi=w.get('doi'), title=w.get('title'), year=w.get('publication_year'),
                                         type=w.get('type'), pi_byline=bool(matches), school_via=ties,
                                         authorships=matches))
            positive = [o for o in observations if o['pi_byline'] and o['school_via'] and o['type'] not in NOT_PAPERS]
            if not appointment(own, int(r['year'])):
                status = 'outside_appointment'
            elif positive:
                status = 'cached_school_candidate_identity_review' if reviews[rank]['category'] == 'identity_review' else 'cached_school_candidate'
            elif ws:
                status = 'cached_other_school_or_author'
            else:
                status = 'metadata_not_cached'
            c.execute('insert or replace into outcomes values(?,?,?,?)', (rank, key, status, json.dumps(dict(reference=r, observations=observations))))
            counts[status] += 1
        c.commit()
        report.append(dict(rank=rank, school=school, pi=pi, counts=dict(counts)))
        print(json.dumps(report[-1], ensure_ascii=False), flush=True)
    (OUT / 'cache-results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')


def dump_records(c):
    """Read all needed DBLP publication originals once, including ee and page ranges."""
    from dblp_dump_pages import records
    out = OUT / 'dblp-records.json'
    if out.exists():
        return
    want = {key for (key,) in c.execute('select distinct key from references_') if not key.startswith('title:')}
    found = {}
    for key, body in records(P.DBLP_DUMP_XML):
        if key not in want:
            continue
        def texts(tag):
            return [html.unescape(re.sub('<[^>]+>', '', x)) for x in re.findall('<' + tag + r'\b[^>]*>(.*?)</' + tag + '>', body, re.S)]
        found[key] = dict(title=next(iter(texts('title')), ''), authors=texts('author'), ee=texts('ee'),
                          pages=texts('pages'), year=texts('year'), venue=texts('journal') or texts('booktitle'))
    out.write_text(json.dumps(found, ensure_ascii=False))
    print(json.dumps(dict(dblp_originals=len(found), wanted=len(want))), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=['index', 'analyze', 'dump'])
    args = ap.parse_args()
    with database() as c:
        {'index': index, 'analyze': analyze, 'dump': dump_records}[args.command](c)


if __name__ == '__main__':
    main()
