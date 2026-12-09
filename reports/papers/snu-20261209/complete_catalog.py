"""Complete publication/page metadata for the retained original person catalog.

No person binding is created. Every previous person and publication is checked.
"""
import collections
import gzip
import hashlib
import html
import json
import re

import atlas_paths as P
from dblp_dump_persons import AUTH, DOI, ORC, TITLE, YEAR, records, text, base

root = P.SCRATCH / 'snu-papers-20261209'
assert P.CODE.resolve() == (root / 'private-snu').resolve()
dest = P.data_w('dblp-dump-persons-school.json.gz', 'snu')
prior = json.load(gzip.open(dest, 'rt'))
catalog = json.load(gzip.open(root / 'original-person-catalog.json.gz', 'rt'))
persons = {pid: dict(rec, pubs=[]) for pid, rec in prior['persons'].items()}
for pid, rec in catalog['persons'].items():
    assert hashlib.sha256(rec['xml'].encode()).hexdigest() == rec['sha256']
    if pid in persons:
        assert all(persons[pid][k] == rec[k] for k in ('names', 'urls', 'affiliations', 'orcid', 'disambiguation')), pid
    persons[pid] = dict(rec, pubs=[])
owner = collections.defaultdict(set)
for pid, rec in persons.items():
    for name in rec['names']:
        owner[name].add(pid)
pages = {}
for typ, key, body in records():
    if typ in ('www', 'data'):
        continue
    authors = [(text(a), (ORC.search(attr) or [None, None])[1]) for attr, a in AUTH.findall(body)]
    hits = {pid for name, _ in authors for pid in owner.get(name, ())}
    if not hits:
        continue
    title, year = TITLE.search(body), YEAR.search(body)
    pub = dict(key=key, type=typ, title=text(title.group(1)) if title else '', year=int(year.group(1)) if year else None,
               dois=sorted({html.unescape(d).strip().lower() for d in DOI.findall(body)}), authors=[list(a) for a in authors])
    for pid in hits:
        persons[pid]['pubs'].append(pub)
    if typ in ('article', 'inproceedings', 'incollection'):
        match = re.search(r'<pages>([^<]*)</pages>', body)
        if match:
            pages[key] = html.unescape(match.group(1)).strip()
for pid, old in prior['persons'].items():
    assert persons[pid]['names'] == old['names']
    old_pubs = {json.dumps(p, sort_keys=True) for p in old['pubs']}
    new_pubs = {json.dumps(p, sort_keys=True) for p in persons[pid]['pubs']}
    assert old_pubs <= new_pubs, ('Original publication lost', pid)
by_name = collections.defaultdict(list)
for pid, rec in persons.items():
    for name in rec['names']:
        by_name[base(name)].append(pid)
for source, value in ((dest, dict(dump=P.DBLP_DUMP_FILE, persons=persons, by_name=dict(by_name))),
                      (P.data_w('dblp-dump-pages-school.json.gz', 'snu'), dict(dump=P.DBLP_DUMP_FILE, pages=pages))):
    temporary = source.with_name(source.name + '.catalog.tmp.gz')
    with gzip.open(temporary, 'wt') as stream:
        json.dump(value, stream, ensure_ascii=False)
    temporary.replace(source)
print(json.dumps(dict(persons=len(persons), original_persons_preserved=len(prior['persons']),
                      distinct_publications=len({p['key'] for r in persons.values() for p in r['pubs']}), page_ranges=len(pages))))
