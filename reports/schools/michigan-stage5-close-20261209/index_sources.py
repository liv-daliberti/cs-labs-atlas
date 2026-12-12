"""Retain complete Michigan work and pinned DBLP discovery evidence; grant no identity."""
import collections
import datetime as dt
import gzip
import hashlib
import html
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import unicodedata
import zlib

source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
from dblp_dump_persons import records, text, AUTH, ORC, DOI, URL, NOTE, TITLE, YEAR

task = P.SCRATCH / 'michigan-stage5-close-20261209'
intake = json.loads((task / 'root/intake.json').read_text())['source_cases']
out = task / ('source-index-' + os.environ['SLURM_JOB_ID'])
out.mkdir()


def fold(value):
    value = unicodedata.normalize('NFKD', re.sub(r'\s+\d{4}$', '', str(value)))
    return re.sub('[^a-z0-9]', '', value.lower().replace('ı', 'i'))


def stat(path):
    s = path.stat()
    return dict(bytes=s.st_size, modified_ns=s.st_mtime_ns)


def write(name, value):
    (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


forms = collections.defaultdict(set)
author_ids = collections.defaultdict(set)
candidate_pids = collections.defaultdict(set)
queries = {}
for row in intake:
    name, census, native = row['name'], row['census'], row['native_pi'] or {}
    aliases = [name] + census.get('aliases', []) + native.get('names', [])
    variants = set()
    for alias in aliases:
        clean = re.sub(r'\s*\[[^]]*\]', '', alias).strip()
        variants.add(fold(clean))
        tokens = clean.replace('(', ' ').replace(')', ' ').split()
        variants.add(fold(' '.join(t for t in tokens if len(t.rstrip('.')) != 1)))
    for variant in variants - {''}:
        forms[variant].add(name)
    lead = census.get('candidate_source_id') or ''
    for value in [lead] + native.get('oaAuthorIds', []) + native.get('reviewedOpenAlex', []):
        if re.fullmatch(r'(?:https://openalex.org/)?A\d+', value):
            author_ids[value.rsplit('/', 1)[-1]].add(name)
    if '/pid/' in lead:
        candidate_pids[lead.rstrip('/')].add(name)
    queries[name] = dict(name_forms=sorted(variants - {''}), candidate_source_id=lead,
                         native_author_ids=native.get('oaAuthorIds', []))
write('queries.json', dict(cases=queries, qualification='Discovery forms and IDs only; no aliases, identities or dates are approved.'))

db = sqlite3.connect(out / 'raw-leads.sqlite')
db.executescript('CREATE TABLE works(id INTEGER PRIMARY KEY, location TEXT, body BLOB);'
                 'CREATE TABLE matches(person TEXT, work_row INTEGER, positions TEXT);'
                 'CREATE INDEX person_match ON matches(person);')
sources, pages, total = [], [], 0
for logical in ('openalex-sweep.sqlite', 'pi-works.sqlite'):
    path = P.data(logical, 'michigan')
    before = stat(path)
    original = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    if logical == 'openalex-sweep.sqlite':
        cursor = original.execute('SELECT year,page,body FROM pages ORDER BY year,page')
        def bodies():
            for year, page, compressed in cursor:
                works = json.loads(zlib.decompress(compressed))
                if isinstance(works, dict):
                    works = works['results']
                location = dict(source=str(path), year=year, page=page,
                                compressed_sha256=hashlib.sha256(compressed).hexdigest())
                pages.append(dict(location, rows=len(works)))
                for work in works:
                    yield dict(location, work=work['id']), work
    else:
        def bodies():
            for work_id, compressed in original.execute('SELECT id,body FROM works ORDER BY id'):
                yield dict(source=str(path), work=work_id,
                           compressed_sha256=hashlib.sha256(compressed).hexdigest()), json.loads(zlib.decompress(compressed))
    count = 0
    for location, work in bodies():
        count += 1
        hits = collections.defaultdict(list)
        for position, authorship in enumerate(work.get('authorships') or []):
            author = authorship.get('author') or {}
            people = forms.get(fold(authorship.get('raw_author_name') or ''), set()) | forms.get(fold(author.get('display_name') or ''), set())
            people |= author_ids.get(str(author.get('id') or '').rsplit('/', 1)[-1], set())
            for person in people:
                hits[person].append(position)
        if hits:
            payload = zlib.compress(json.dumps(work, ensure_ascii=False).encode())
            row_id = db.execute('INSERT INTO works(location,body)VALUES(?,?)', (json.dumps(location), payload)).lastrowid
            db.executemany('INSERT INTO matches VALUES(?,?,?)', [(p, row_id, json.dumps(pos)) for p, pos in hits.items()])
        if count % 10000 == 0:
            db.commit()
            print('RAW_WORKS', logical, count, flush=True)
    db.commit()
    original.close()
    assert before == stat(path), ('Source changed', path)
    sources.append(dict(logical_name=logical, path=str(path), signature=before, rows=count, unchanged=True))
    total += count
folder = out / 'retained-work-leads'
folder.mkdir()
lead_summary = {}
for name in queries:
    rows = []
    for location, body, positions in db.execute('SELECT w.location,w.body,m.positions FROM matches m JOIN works w ON w.id=m.work_row WHERE m.person=? ORDER BY w.id', (name,)):
        rows.append(dict(location=json.loads(location), discovery_positions=json.loads(positions), original_work=json.loads(zlib.decompress(body))))
    path = folder / (name.replace('/', '_') + '.json.gz')
    path.write_bytes(gzip.compress(json.dumps(rows, ensure_ascii=False).encode()))
    lead_summary[name] = dict(rows=len(rows), path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
db.close()
write('retained-receipt.json', dict(sources=sources, total_retained_records=total, pages=pages, cases=lead_summary,
      qualification='Complete retained name/ID discovery inventory, including conflicting versions. No admission or absence conclusion.'))
print('RAW_INDEX_READY', out, flush=True)

dump_before = stat(P.DBLP_DUMP_XML)
persons = {}
originals = sqlite3.connect(out / 'dblp-originals.sqlite')
originals.executescript('CREATE TABLE persons(pid TEXT PRIMARY KEY,sha256 TEXT,body BLOB);'
                       'CREATE TABLE publications(key TEXT PRIMARY KEY,sha256 TEXT,body BLOB,metadata TEXT);'
                       'CREATE TABLE links(author TEXT,key TEXT);CREATE INDEX author_link ON links(author);')
count = 0
for typ, key, body in records():
    count += 1
    if typ != 'www' or not key.startswith('homepages/'):
        continue
    pid = 'https://dblp.org/pid/' + key.split('/', 1)[1]
    names = [text(a) for _, a in AUTH.findall(body)]
    if pid not in candidate_pids and not any(fold(n) in forms for n in names):
        continue
    urls, notes = [text(u) for u in URL.findall(body)], NOTE.findall(body)
    raw = body.encode()
    sha = hashlib.sha256(raw).hexdigest()
    persons[pid] = dict(names=names, urls=urls, affiliations=[text(v) for k, v in notes if k == 'affiliation'],
                        disambiguation=any(k == 'disambiguation' for k, _ in notes),
                        record_key=key, record_sha256=sha, original_store=str(out / 'dblp-originals.sqlite'),
                        orcid=sorted({m.group(1) for u in urls for m in [re.search(r'orcid.org/([0-9X-]{19})', u)] if m}),
                        qualification='ORCIDs and person candidates are unreviewed provider metadata.')
    originals.execute('INSERT INTO persons VALUES(?,?,?)', (pid, sha, zlib.compress(raw)))
originals.commit()
write('person-discovery.json', dict(persons=persons, full_dump_records=count))
print('DBLP_PERSONS_READY', len(persons), count, flush=True)
exact_names = {n for p in persons.values() for n in p['names']}
count = matched = 0
for typ, key, body in records():
    count += 1
    if typ in ('www', 'data'):
        continue
    authors = [(text(a), (ORC.search(attr) or [None, None])[1]) for attr, a in AUTH.findall(body)]
    hits = set(n for n, _ in authors) & exact_names
    if not hits:
        continue
    title, year = TITLE.search(body), YEAR.search(body)
    sha = hashlib.sha256(body.encode()).hexdigest()
    pub = dict(key=key, type=typ, title=text(title.group(1)) if title else '', year=int(year.group(1)) if year else None,
               dois=sorted({html.unescape(d).strip().lower() for d in DOI.findall(body)}), authors=authors, record_sha256=sha)
    originals.execute('INSERT INTO publications VALUES(?,?,?,?)', (key, sha, zlib.compress(body.encode()), json.dumps(pub)))
    originals.executemany('INSERT INTO links VALUES(?,?)', [(n, key) for n in hits])
    matched += 1
    if matched % 10000 == 0:
        originals.commit()
        print('DBLP_MATCHED', matched, 'scanned', count, flush=True)
originals.commit()
assert dump_before == stat(P.DBLP_DUMP_XML), 'Pinned dump changed'
summary = {}
folder = out / 'dblp-person-leads'
folder.mkdir()
for name in queries:
    candidates = {}
    for pid, person in persons.items():
        if name not in candidate_pids.get(pid, set()) and not any(name in forms.get(fold(n), set()) for n in person['names']):
            continue
        pubs = {}
        for alias in person['names']:
            for pub_key, metadata in originals.execute('SELECT p.key,p.metadata FROM links l JOIN publications p ON p.key=l.key WHERE l.author=?', (alias,)):
                pubs[pub_key] = json.loads(metadata)
        candidates[pid] = dict(person, pubs=list(pubs.values()))
    path = folder / (name.replace('/', '_') + '.json.gz')
    path.write_bytes(gzip.compress(json.dumps(dict(person=name, persons=candidates), ensure_ascii=False).encode()))
    summary[name] = dict(path=str(path), candidates=len(candidates), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
originals.close()
write('dblp-receipt.json', dict(dump=str(P.DBLP_DUMP_XML), signature=dump_before, first_pass_records=count,
      second_pass_records=count, matching_publications=matched, cases=summary, source_unchanged=True,
      code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
      qualification='Complete two-pass pinned dump. Exact numbered author strings stay separate. No scientific write or identity approval.'))
print('COMPLETE_SOURCE_INDEX_READY', out, flush=True)
