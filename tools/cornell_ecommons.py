"""DSpace 7 thesis repositories as a student source. Originally Cornell eCommons; since 2026-12-01 also UMD DRUM (`--school umd`, SCHOOLS below).

Cornell eCommons (DSpace 7) PhD dissertations as a student source (stage 6, source 1 in the preference order): the record's chair
(`dc.contributor.chair`, older records `dc.contributor.advisor`), committee, author, title, year and discipline.

Reads the repository's own REST API (https://ecommons.cornell.edu/server/api/discover/search/objects), never the web front end: robots.txt
(checked 2026-11-24, no AI-agent group, Crawl-delay 2) disallows /search, /browse/*, /entities/*, /server/opensearch and similar but not /server/api.
The OAI-PMH endpoint answers only deleted headers for the thesis collections, so it is not usable for this. Pages go through school_web.live
(robots, per-host delay, stored bytes with sha256 in the school's capture container), so a rerun reuses them.

crawl   fetch every page (size 100) of PhD records issued 2016-2027, DELAY seconds apart
parse   read the stored pages into <out>.json: handle, author, title, year, discipline, degree, chair, committee, url, page url + sha256
UMD DRUM (api.drum.lib.umd.edu, robots checked 2026-12-01: allowed, Crawl-delay 2): `dc.type` Dissertation (PhD) and Thesis (masters) issued
2016-2027, adviser in `dc.contributor.advisor`, unit in `dc.contributor.department`.
usage: cornell_ecommons.py crawl|parse [--school cornell|umd] [--delay 2.5] [--limit-pages N] [--out PATH]
"""
import argparse
import json
import sys
import urllib.parse
import zlib
from pathlib import Path

import atlas_paths as P  # noqa: E402
import school_web as W  # noqa: E402

SCHOOLS = {
    'cornell': dict(api='https://ecommons.cornell.edu/server/api/discover/search/objects',
                    query='thesis.degree.level:"Doctor of Philosophy" AND dc.date.issued:[2016 TO 2027]', name='eCommons', out='ecommons-phd.json'),
    'umd': dict(api='https://api.drum.lib.umd.edu/server/api/discover/search/objects',
                query='(dc.type:Dissertation OR dc.type:Thesis) AND dc.date.issued:[2016 TO 2027]', name='DRUM', out='drum-theses.json'),
}
KEY = 'cornell'
API = SCHOOLS[KEY]['api']
QUERY = SCHOOLS[KEY]['query']


def page_url(n, school=KEY):
    q = dict(query=SCHOOLS[school]['query'], dsoType='ITEM', size=100, page=n, sort='dc.date.issued,asc')
    return SCHOOLS[school]['api'] + '?' + urllib.parse.urlencode(q)


def vals(meta, k):
    return [v['value'] for v in meta.get(k) or [] if v.get('value')]


def records(doc, page, sha):
    """Rows of one search-result JSON document."""
    out = []
    for o in doc['_embedded']['searchResult']['_embedded']['objects']:
        it = o['_embedded']['indexableObject']
        m = it.get('metadata') or {}
        chair = vals(m, 'dc.contributor.chair') or vals(m, 'dc.contributor.advisor')
        issued = (vals(m, 'dc.date.issued') or [''])[0]
        dtype = (vals(m, 'dc.type') or [None])[0]   # DRUM: 'Dissertation' (PhD) or 'Thesis' (masters); eCommons uses thesis.degree.*
        level = (vals(m, 'thesis.degree.level') or [None])[0] or {'Dissertation': 'Doctor of Philosophy', 'Thesis': 'Master'}.get(dtype)
        out.append(dict(handle=it.get('handle'), url=f"https://hdl.handle.net/{it.get('handle')}", title=it.get('name'),
                        author=(vals(m, 'dc.contributor.author') or [None])[0], year=int(issued[:4]) if issued[:4].isdigit() else None,
                        discipline=(vals(m, 'thesis.degree.discipline') or vals(m, 'dc.contributor.department') or [None])[0],
                        degree=(vals(m, 'thesis.degree.name') or [dtype])[0], level=level, chair=chair, chair_field='dc.contributor.chair' if vals(m, 'dc.contributor.chair') else 'dc.contributor.advisor',
                        committee=vals(m, 'dc.contributor.committeeMember'), page_url=page, page_sha256=sha))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['crawl', 'parse'])
    ap.add_argument('--delay', type=float, default=2.5)
    ap.add_argument('--limit-pages', type=int, default=0)
    ap.add_argument('--out', default=None)
    ap.add_argument('--school', default=KEY, choices=sorted(SCHOOLS))
    a = ap.parse_args(argv)
    cfg = SCHOOLS[a.school]
    c = W.con(a.school)
    rows, n, total = [], 0, None
    while True:
        url = page_url(n, a.school)
        r = W.live(c, url, min_delay=a.delay) if a.cmd == 'crawl' else (lambda x: x if x else None)(c.execute('select status, sha256 from live where url=?', (url,)).fetchone())
        if r is None or r[0] != 200:
            print(json.dumps(dict(stop=url, status=r and r[0])), flush=True)
            break
        raw = c.execute('select raw_zlib from live where url=?', (url,)).fetchone()[0]
        doc = json.loads(zlib.decompress(raw))
        page = doc['_embedded']['searchResult']['page']
        total = page['totalPages']
        rows += records(doc, url, r[1])
        n += 1
        if n % 10 == 0:
            print(json.dumps(dict(pages=n, of=total, rows=len(rows))), flush=True)
        if n >= total or (a.limit_pages and n >= a.limit_pages):
            break
    if a.cmd == 'parse':
        out = Path(a.out) if a.out else P.data_w('census-faculty.json', a.school).with_name(cfg['out'])
        out.write_text(json.dumps(dict(school=a.school, source=f"{cfg['name']} REST API discover/search/objects", query=cfg['query'], rows=rows), indent=1, ensure_ascii=False))
        print(json.dumps(dict(rows=len(rows), out=str(out))))
    else:
        print(json.dumps(dict(pages=n, of=total, rows=len(rows))))


if __name__ == '__main__':
    main(sys.argv[1:])
