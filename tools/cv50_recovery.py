"""Restartable, bounded recovery of the frozen first fifty CV-gap labs.

Collects evidence into a private batch database; never waives native admission.
The local metadata pass precedes any network lookup. Each source observation and
candidate disposition is retained, including namesakes and other-school works.
"""
import argparse
import collections
import gzip
import hashlib
import html
import json
import os
import re
import sqlite3
import subprocess
import zlib
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import atlas_paths as P
from pihier.common import AFF, INST, NOT_PAPERS, norm_title, ndoi, read, school_scope_work
from pihier.names import Name
from pihier.papers import _authorship_school_via
from pihier.periods import contains

BASE = P.ROOT / 'reports/labs/cv-gaps-20261207'
OUT = BASE / 'first50-recovery'

# Owned/institutional sources identified during the first50 source review.
OWN_URLS = {
    1: ['https://www.cse.zju.edu.cn/2023/1026/c72511a2817867/page.htm', 'https://person.zju.edu.cn/lix'],
    2: ['https://cfm.uestc.edu.cn/~shenht/'],
    3: ['https://db.whu.edu.cn/e8_af_be_e7_a8_8b_e7_bb_84_e6_88_90_e5_91_98.html', 'https://cs.whu.edu.cn/info/1019/2850.htm'],
    4: ['https://is.mpg.de/~bs/'],
    5: ['https://www.cs.cit.tum.de/camp/members/cv-nassir-navab/'],
    6: ['https://person.zju.edu.cn/yiyang/', 'https://reler.net/'],
    7: ['https://faculty.washington.edu/yinhai/publications.html'],
    8: ['https://pulp-platform.org/publications.html'],
    9: ['https://person.zju.edu.cn/fanzhang'],
    10: ['https://aisecure.github.io/'],
    11: ['https://alregib.ece.gatech.edu/publication/'],
    12: ['https://web.mit.edu/cocosci/josh.html'],
    13: ['https://www.epfl.ch/labs/tom/publications/'],
    14: ['https://www.cs.tsinghua.edu.cn/info/1131/3603.htm'],
    15: ['https://www.cs.sjtu.edu.cn/jiaoshiml/huangzheng.html'],
    16: ['https://faculty.uestc.edu.cn/guolei1/zh_CN/index.htm', 'https://faculty.uestc.edu.cn/guolei1/zh_CN/lwcg/264183/list/index.htm'],
    17: ['https://cs.seu.edu.cn/zqgao/main.htm'],
    18: ['https://cs.whu.edu.cn/info/1019/2479.htm'],
    19: ['https://bdda.cuhk.edu.hk/publications-hm'],
    20: ['https://cse.hkust.edu.hk/~leichen/'],
    21: ['https://storage.cs.tsinghua.edu.cn/~jiwu-shu/'],
    22: ['https://auto.ustc.edu.cn/2021/0510/c25977a484918/page.htm'],
    23: ['https://vision.ee.ethz.ch/en/members/get_member.cgi?id=1'],
    24: ['https://engineering.purdue.edu/SMART/Publications/Allebach'],
    25: ['https://sites.google.com/view/xinranli/'],
    26: ['https://zsubfuncz.github.io/zihanzhang.github.io/'],
    27: ['https://www.cs.cityu.edu.hk/~jia/'],
    28: ['https://yann.lecun.com/'],
    29: ['https://www.cs.cmu.edu/~ahw/'],
    30: ['https://blogs.ntu.edu.sg/multi-net-lab/chng-eng-siong/'],
    31: ['https://www.ln.edu.hk/ds/staff/yaoxin'],
    32: ['https://www.hfp.tum.de/css/team/prof-dr-juergen-pfeffer/'],
    33: ['https://ml.cs.tsinghua.edu.cn/~jun/index.shtml'],
    34: ['https://homepage.hit.edu.cn/SunXIn'],
    35: ['https://junwei-lu.github.io/'],
    36: ['https://www.bme.jhu.edu/people/faculty/xiaoqin-wang/', 'https://wanglab.johnshopkins.edu/publication.html'],
    37: ['https://www.au.tsinghua.edu.cn/info/1076/3185.htm'],
    38: ['https://users.ece.cmu.edu/~byronyu/pubs.shtml'],
    39: ['https://sigma.whu.edu.cn/'],
    40: ['https://www.ece.utoronto.ca/people/jacobsen-h-a/'],
    41: ['https://nlp.csai.tsinghua.edu.cn/~lzy/'],
    42: ['https://las.inf.ethz.ch/publications'],
    43: ['https://cocosci.princeton.edu/publications.php'],
    44: ['https://www.cse.cuhk.edu.hk/~byu/publications.html'],
    45: ['https://people.eecs.berkeley.edu/~russell/publications.html'],
    46: ['https://zhusongchun.net/'],
    47: ['https://neuroeng.org/director'],
    48: ['https://www.au.tsinghua.edu.cn/info/1078/3126.htm'],
    49: ['https://chinmayhegde.github.io/pubs/'],
    50: ['https://people.eecs.berkeley.edu/~svlevine/'],
}


def packets():
    return json.loads((BASE / 'first50/packets-current.json').read_text())


def database(source_worker=False):
    OUT.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(OUT / ('owned.sqlite' if source_worker else 'recovery.sqlite'), timeout=120)
    c.execute('pragma cache_size=-262144')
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
        # Static metadata caches are large SQLite blobs on NFS. Read their
        # bytes sequentially once rather than performing thousands of remote
        # SQLite page reads. Mutable/WAL stores retain the ordinary reader.
        memory = None
        if not Path(str(path) + '-wal').exists() and not Path(str(path) + '-journal').exists():
            before = path.stat()
            raw = path.read_bytes()
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise RuntimeError('Metadata cache changed during read: ' + str(path))
            memory = sqlite3.connect(':memory:')
            memory.deserialize(raw)
            del raw
        cursor = (memory or src).execute('select body from ' + ('pages' if kind == 'sweep' else 'works'))
        for (body,) in cursor:
            value = json.loads(zlib.decompress(body))
            yield from value if isinstance(value, list) else [value]
        if memory is not None:
            memory.close()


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
        families = {part for p in labs for name in p['pi_record']['names']
                    for words in [name.lower().replace(',', ' ').split()] if words
                    for part in (words[0], words[-1])}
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
                    for a in w.get('authorships') or []:
                        raw = a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or ''
                        words = raw.lower().replace(',', ' ').split()
                        if words and (words[0] in families or words[-1] in families) and any(nm.match(raw) for nm in names):
                            hit = True
                            break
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
    # Separate equalities use both composite indexes. The equivalent OR query
    # chooses school-only scans and rereads enormous metadata blobs on NFS.
    rows = c.execute('select body from works where school=? and doi=?', (school, doi)).fetchall() if doi else []
    if title:
        rows += c.execute('select body from works where school=? and title=?', (school, title)).fetchall()
    found = [json.loads(zlib.decompress(row[0])) for row in rows]
    return list({w['id']: w for w in found}.values())


def resolve(c):
    """Resolve all uncached candidate DOIs with small, budgeted list requests."""
    from oa_api import Client, OAError
    wanted = collections.defaultdict(set)
    for p in packets():
        for (body,) in c.execute('select body from references_ where rank=?', (p['rank'],)):
            r = json.loads(body)
            doi = ndoi(r.get('doi'))
            if doi and not match_works(c, p['school'], r):
                wanted[doi].add(p['school'])
    client = Client(cap=250, floor=6000, kind='cv50-recovery-doi')
    dois = sorted(wanted)
    for start in range(0, len(dois), 50):
        batch = dois[start:start + 50]
        query = 'doi:' + '|'.join(batch)
        cache_key = 'https://api.openalex.org/works?filter=' + query
        if c.execute('select 1 from requests where url=?', (cache_key,)).fetchone():
            continue
        try:
            value, _ = client.get('works', {'filter': query, 'per-page': 200})
        except OAError as exc:
            print(json.dumps(dict(resolution_stopped=str(exc))), flush=True)
            break
        c.execute('insert or replace into requests values(?,?,?,datetime(\'now\'))',
                  (cache_key, 200, zlib.compress(json.dumps(value).encode())))
        for w in (value or {}).get('results') or []:
            for school in wanted.get(ndoi(w.get('doi')), []):
                c.execute('insert or replace into works values(?,?,?,?,?)',
                          (school, w['id'], ndoi(w.get('doi')), norm_title(w.get('title')), zlib.compress(json.dumps(w).encode())))
        c.commit()
        print(json.dumps(dict(doi_batch=start // 50 + 1, total_dois=len(dois), works=len((value or {}).get('results') or []), credits=client.used)), flush=True)
    analyze(c)


def expand(c):
    """Add owned-CV leads that the original namesake bibliography never listed."""
    from labpage_audit import PaperIndex
    from labpage_recover import classify, pi_fams
    source = sqlite3.connect(OUT / 'owned.sqlite')
    for p in packets():
        rank, school = p['rank'], p['school']
        with gzip.open(P.data('lab_papers.jsonl.gz', school), 'rt') as f:
            native = [r for line in f if (r := json.loads(line))['pi'] == p['pi']]
        held = PaperIndex(native)
        count = 0
        for url, sha, raw in source.execute('select url,sha256,entry from source_entries where rank=?', (rank,)).fetchall():
            entry = json.loads(raw)
            reason, title, flags = classify(entry, pi_fams(p['pi_record']), ())
            if reason or not title or held.match(entry)[0]:
                continue
            doi = next((m.group(0).rstrip(').,') for link in entry.get('links') or []
                        if (m := re.search(r'10\.\d{4,9}/[^\s?#]+', link))), None)
            key = 'owned:' + hashlib.sha1(norm_title(title).encode()).hexdigest()
            ref = dict(title=title, year=entry['year'], doi=doi, venue=entry.get('venue'), url=url,
                       quote=entry.get('quote'), links=entry.get('links'), key=key,
                       sources=[dict(source_kind='owned_cv', url=url, sha256=sha, quote=entry.get('quote'))], flags=flags)
            c.execute('insert or ignore into references_ values(?,?,?)', (rank, key, json.dumps(ref, ensure_ascii=False)))
            count += 1
        c.commit()
        print(json.dumps(dict(rank=rank, owned_cv_leads=count)), flush=True)


def emit(c):
    """Materialize real recovery inputs; native gates still decide retention."""
    from labpage_audit import PaperIndex
    from pihier.papers import not_a_paper
    from pihier.names import name_toks
    reviews = {r['rank']: r for r in json.loads((BASE / 'first50/reviews.json').read_text())}
    cases = packets()
    wanted = {pid for p in cases for pid in p['pi_record'].get('dblp') or []}
    global_people_file = P.data('dblp-dump-persons.json.gz')
    global_people = ({pid: rec for pid, rec in read(global_people_file).get('persons', {}).items() if pid in wanted}
                     if global_people_file.exists() else {})
    people = {}; natives = {}; output = collections.defaultdict(list); receipt = []
    for p in cases:
        rank, school, pi = p['rank'], p['school'], p['pi']
        if school not in people:
            ids = {pid for q in cases if q['school'] == school for pid in q['pi_record'].get('dblp') or []}
            people[school] = {pid: rec for pid, rec in global_people.items() if pid in ids}
            file = P.data('dblp-dump-persons-school.json.gz', school)
            if file.exists():
                people[school].update({pid: rec for pid, rec in read(file).get('persons', {}).items() if pid in ids})
            targets = {q['pi'] for q in cases if q['school'] == school}
            natives[school] = collections.defaultdict(list)
            for line in gzip.open(P.data('lab_papers.jsonl.gz', school), 'rt'):
                row = json.loads(line)
                if row['pi'] in targets:
                    natives[school][row['pi']].append(row)
        native = natives[school][pi]
        held = PaperIndex(native); counts = collections.Counter(); seen = set()
        nm = Name(p['pi_record']['names'])
        for key, body in c.execute('select key,body from references_ where rank=? order by key', (rank,)).fetchall():
            ref = json.loads(body)
            if re.sub(r'^https?://dblp[.]org/rec/', '', key).startswith('reference/'):
                counts['nonpaper:reference_entry'] += 1; continue
            if held.match(dict(ref, links=[*(ref.get('links') or []), *(['https://doi.org/' + ref['doi']] if ref.get('doi') else [])]))[0]:
                counts['already_held'] += 1; continue
            owned = any(s.get('source_kind') == 'owned_cv' for s in ref.get('sources') or [])
            # A generally correct person record cannot settle individual
            # publications in a case already flagged for namesake review.
            if reviews[rank]['category'] == 'identity_review' and not owned:
                counts['identity_unresolved'] += 1; continue
            matches = []
            for w in match_works(c, school, ref):
                if w.get('type') in NOT_PAPERS or not 2016 <= int(w.get('publication_year') or 0) <= 2026:
                    continue
                if str(w.get('publication_date') or '0000') > '2026-12-07':
                    continue
                scoped = school_scope_work(w, school)
                ties = []
                for a in scoped.get('authorships') or []:
                    raw = a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or ''
                    tokens = name_toks(raw)
                    if not nm.match(raw) or (len(tokens) > 1 and (len(tokens[0]) == 1 or len(tokens[-1]) == 1)):
                        continue
                    ties += _authorship_school_via(scoped, a, 'https://openalex.org/' + INST[school], re.compile(AFF[school], re.I), school=school)
                if ties:
                    matches.append((w, ties))
            if not matches:
                counts['school_or_metadata_unconfirmed'] += 1; continue
            if not appointment(p['pi_record'], int(ref['year'])):
                counts['outside_appointment'] += 1; continue
            # One source edition at a time; actual edition selection is native.
            for w, ties in matches:
                if held.match(dict(title=w.get('title'), links=[w.get('doi') or '', w['id']]))[0]:
                    counts['resolved_already_held'] += 1; continue
                kind = 'labpage' if owned else 'dblp'
                rec = next((r for pid in p['pi_record'].get('dblp') or []
                            for r in (people[school].get(pid) or {}).get('pubs') or [] if r['key'] == key), None)
                if kind == 'dblp' and rec is None:
                    counts['owned_dblp_record_absent'] += 1; continue
                byline = [re.sub(r'\s+\d{4}$', '', a[0]) for a in rec['authors']] if rec else [
                    a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '' for a in w.get('authorships') or []]
                if not any(nm.match(n) for n in byline):
                    counts['pi_not_on_source_byline'] += 1; continue
                row = dict(pi=pi, title=ref['title'] if rec else w['title'], year=int(ref['year']),
                           doi=ref.get('doi') if rec else ndoi(w.get('doi')) or None,
                           venue=((w.get('primary_location') or {}).get('source') or {}).get('display_name') or ref.get('venue'),
                           type=w.get('type'), byline=byline, arxiv=None,
                           evidence=dict(basis='openalex_authorship', oa=w['id'], school_via=ties[:3], openalex_work=w,
                                         url=ref.get('url'), cv50_rank=rank, cv50_reference=key,
                                         **(dict(owned_listing=ref['sources']) if owned else {})))
                row['dblp_key' if kind == 'dblp' else 'key'] = key
                why = not_a_paper(row)
                if why:
                    counts['nonpaper:' + why] += 1; continue
                ident = (kind, ndoi(row.get('doi')) or norm_title(row['title']))
                if ident in seen:
                    continue
                seen.add(ident); output[school, kind].append(row); counts['recovery_input'] += 1
        receipt.append(dict(rank=rank, school=school, pi=pi, before=len(native), counts=dict(counts)))
        print(json.dumps(receipt[-1], ensure_ascii=False), flush=True)
    for file in sorted((OUT / 'primary').glob('[0-9][0-9].json')):
        proof = json.loads(file.read_text())
        if not proof.get('evidence'):
            continue
        rank = proof['rank']; p = next(p for p in packets() if p['rank'] == rank)
        ref = next(r for r in p['shortlist']['candidates'] if norm_title(r['title']) == norm_title(proof['title']))
        key = ref['key']; school = p['school']
        rec = next((r for pid in p['pi_record'].get('dblp') or []
                    for r in (people[school].get(pid) or {}).get('pubs') or [] if r['key'] == key), None)
        if not rec or not appointment(p['pi_record'], int(ref['year'])):
            continue
        byline = [re.sub(r'\s+\d{4}$', '', a[0]) for a in rec['authors']]
        row = dict(pi=p['pi'], dblp_key=key, title=ref['title'], year=int(ref['year']), doi=ref.get('doi'),
                   venue=ref.get('venue'), byline=byline, arxiv=None,
                   type='proceedings-article' if rec['type'] == 'inproceedings' else 'article', evidence=proof['evidence'])
        previous = [i for i, r in enumerate(output[school, 'dblp']) if (r['pi'], r['dblp_key']) == (p['pi'], key)]
        if previous:
            output[school, 'dblp'][previous[0]] = row
        else:
            output[school, 'dblp'].append(row)
        item = next(r for r in receipt if r['rank'] == rank)
        item['counts']['primary_pdf_recovery'] = 1
    for file in sorted((OUT / 'pdfs').glob('[0-9][0-9].json')):
        batch = json.loads(file.read_text())
        p = next(p for p in packets() if p['rank'] == batch['rank'])
        for recovery in batch.get('recoveries') or []:
            kind, row = recovery['kind'], recovery['row']
            if kind not in {'dblp', 'labpage'} or row['pi'] != p['pi']:
                raise ValueError('PDF recovery case binding changed')
            evidence = row['evidence']; source = Path(evidence['source_file'])
            if re.search(r'(?:^|[/_.?=&-])(?:posters?|slides?|presentation|supp(?:lement(?:ary)?)?|cv|resume)(?:[/_.?=&-]|$)', evidence.get('url') or '', re.I):
                item = next(r for r in receipt if r['rank'] == p['rank'])
                item['counts']['nonpaper_source_artifact'] = item['counts'].get('nonpaper_source_artifact', 0) + 1
                continue
            if hashlib.sha256(source.read_bytes()).hexdigest() != evidence['pdf_sha256']:
                raise ValueError('Original PDF recovery bytes changed')
            keyfield = 'dblp_key' if kind == 'dblp' else 'key'
            target = output[p['school'], kind]
            if not any((r['pi'], r[keyfield]) == (row['pi'], row[keyfield]) for r in target):
                target.append(row)
                item = next(r for r in receipt if r['rank'] == p['rank'])
                item['counts']['batch_pdf_recovery'] = item['counts'].get('batch_pdf_recovery', 0) + 1
    for school, kind in ((s, k) for s in sorted({p['school'] for p in packets()}) for k in ('dblp', 'labpage')):
        rows = output[school, kind]
        dest = P.data(f'{kind}-recovered.jsonl.gz', school, root=OUT / 'inputs', layout='flat')
        dest.parent.mkdir(parents=True, exist_ok=True)
        with P.gzip_text(dest) as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
    (OUT / 'materialized.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')


def edition_ids(row):
    """Every retained edition participates in the already-held check."""
    return {key for edition in [row, *(row.get('editions') or [])]
            for key in [edition.get('work'), edition.get('oa'),
                        'doi:' + ndoi(edition['doi']) if edition.get('doi') else None] if key}


def new_paper_rows(before, after):
    from labpage_audit import PaperIndex
    held = PaperIndex(before)
    identifiers = set().union(*(edition_ids(row) for row in before)) if before else set()
    return [row for row in after if not edition_ids(row) & identifiers
            and not held.match(dict(row, links=[*(['https://doi.org/' + ndoi(row['doi'])] if row.get('doi') else []), row['oa']]))[0]]


def scientific_provenance(provenance, school):
    """Only the two deliberate recovery inputs may differ between builds."""
    return dict(
        sources={k: (provenance.get(k) or {}).get('sha256') for k in ('openalex_sweep', 'dblp_persons', 'pi_works')},
        inputs={key: value.get('sha256') for key, value in (provenance.get('inputs') or {}).items()
                if Path(key).name not in {'dblp-recovered.jsonl.gz', 'labpage-recovered.jsonl.gz'}},
        reviewed={key: value for key, value in (provenance.get('reviewed_inputs') or {}).items()
                  if key.startswith(('hierarchy/' + school + '/', 'hierarchy/reviewed/'))})


def isolated_env(overlay):
    """An exported main path must not bypass an isolated overlay."""
    env = dict(os.environ, CS_ATLAS_CODE=str(overlay))
    for slot in ('HIERARCHY', 'CENSUS', 'PERIODS', 'LISTINGS', 'CAPTURES', 'SCHOOLS_TREE'):
        env.pop('CS_ATLAS_' + slot, None)
    return env


def isolated_input(overlay, school, name):
    """Match atlas_paths in the child, including overlay_root's school-data mapping."""
    target = P.data(name, school, root=overlay)
    if P.data_layout() == 'school':
        target = overlay / 'school-data' / target.relative_to(overlay / 'schools')
    return target


def native_school(school):
    """Run unchanged native admission twice, differing only in recovery inputs."""
    import overlay_root
    directory = OUT / 'native' / school
    directory.mkdir(parents=True, exist_ok=True)
    receipt = directory / 'result.json'
    if receipt.exists():
        value = json.loads(receipt.read_text())
        if value.get('status') != 'no_qualified_recovery_inputs' and not value.get('routing_verified'):
            raise ValueError('Obsolete unverified native routing receipt; archive it and rerun')
        print(json.dumps(value, ensure_ascii=False), flush=True)
        return
    proposed_rows = []
    for kind in ('dblp', 'labpage'):
        file = P.data(f'{kind}-recovered.jsonl.gz', school, root=OUT / 'inputs', layout='flat')
        if file.exists():
            proposed_rows.extend(json.loads(line) for line in gzip.open(file, 'rt'))
    if not proposed_rows:
        counts = collections.Counter(json.loads(line)['pi'] for line in gzip.open(P.data('lab_papers.jsonl.gz', school), 'rt'))
        value = dict(school=school, additions=0, status='no_qualified_recovery_inputs', labs=[
            dict(rank=p['rank'], school=school, pi=p['pi'], native_before=counts[p['pi']], native_after=counts[p['pi']],
                 recovery_inputs=0, new_distinct_papers=0) for p in packets() if p['school'] == school])
        receipt.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(value, ensure_ascii=False), flush=True)
        return
    overlay = directory / 'overlay'
    overlay_root.build(school, overlay, worktree=os.environ.get('SNAPSHOT_REPO') or Path(__file__).resolve().parents[1])
    env = isolated_env(overlay)

    def build(label):
        target = directory / label
        build_env = dict(env, PI_HIERARCHY_OUT=str(target))
        with (directory / (label + '.log')).open('w') as log:
            subprocess.run([str(P.PY), '-c', 'from pihier.build import build; build(' + repr(school) + ')'],
                           env=build_env, stdout=log, stderr=subprocess.STDOUT, check=True)
        return target / school

    before = build('before')
    inserted = collections.Counter()
    for kind in ('dblp', 'labpage'):
        proposed = P.data(f'{kind}-recovered.jsonl.gz', school, root=OUT / 'inputs', layout='flat')
        if not proposed.exists():
            continue
        target = isolated_input(overlay, school, f'{kind}-recovered.jsonl.gz')
        target.parent.mkdir(parents=True, exist_ok=True)
        existing = [json.loads(line) for line in gzip.open(target, 'rt')] if target.exists() else []
        idfield = 'dblp_key' if kind == 'dblp' else 'key'
        bykey = {(r['pi'], r[idfield]): r for r in existing}
        for line in gzip.open(proposed, 'rt'):
            r = json.loads(line); key = (r['pi'], r[idfield])
            if key not in bykey:
                bykey[key] = r; inserted[r['pi']] += 1
        with P.gzip_text(target) as f:
            for r in bykey.values():
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
    after = build('after') if inserted else before
    before_prov = json.loads((before / 'report.json').read_text())['provenance']
    after_prov = json.loads((after / 'report.json').read_text())['provenance']
    if inserted:
        for kind in ('dblp', 'labpage'):
            target = isolated_input(overlay, school, f'{kind}-recovered.jsonl.gz')
            if target.exists():
                actual = (after_prov.get('inputs') or {}).get(str(target)) or {}
                if actual.get('sha256') != hashlib.sha256(target.read_bytes()).hexdigest():
                    raise RuntimeError(school + ': native build did not read its isolated recovery input')
    if scientific_provenance(before_prov, school) != scientific_provenance(after_prov, school):
        raise RuntimeError(school + ': native scientific inputs changed during comparison; do not publish this result')
    old = collections.defaultdict(list); new = collections.defaultdict(list)
    for output, container in ((before, old), (after, new)):
        for line in gzip.open(output / 'lab_papers.jsonl.gz', 'rt'):
            row = json.loads(line); container[row['pi']].append(row)
    summaries = []; additions = []
    for p in packets():
        if p['school'] != school:
            continue
        pi = p['pi']
        got = new_paper_rows(old[pi], new[pi])
        additions += [dict(r, cv50_rank=p['rank']) for r in got]
        summaries.append(dict(rank=p['rank'], school=school, pi=pi, native_before=len(old[pi]), native_after=len(new[pi]),
                              recovery_inputs=inserted[pi], new_distinct_papers=len(got)))
    with P.gzip_text(directory / 'admitted-additions.jsonl.gz') as f:
        for row in additions:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    value = dict(school=school, labs=summaries, additions=len(additions), before=str(before), after=str(after), routing_verified=True)
    receipt.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(value, ensure_ascii=False), flush=True)


def native_all():
    from concurrent.futures import ThreadPoolExecutor
    schools = sorted({p['school'] for p in packets()})

    def one(school):
        result = subprocess.run([str(P.PY), str(Path(__file__).resolve()), 'native', '--school', school], check=False)
        return dict(school=school, exit_code=result.returncode)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, schools))
    (OUT / 'native-runs.json').write_text(json.dumps(results, indent=2) + '\n')
    if any(r['exit_code'] for r in results):
        raise RuntimeError('Some native builds failed; see per-school before.log/after.log')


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


def owned(c, rank):
    """Use the repository's robots/stop-aware fetcher and exact-quote extractor."""
    import os
    import labpage_audit as la
    from bs4 import BeautifulSoup
    p = next(p for p in packets() if p['rank'] == rank)
    school = p['school']
    original = P.data

    def route(name, school=None, root=None, layout=None):
        if name == 'labpage-audit-captures.sqlite':
            target = original(name, school, root=OUT / 'capture-root', layout='flat')
            target.parent.mkdir(parents=True, exist_ok=True)
            return target
        if name == 'labpage-captures.sqlite':
            source = original(name, school, root=root, layout=layout)
            if source.exists():
                with sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True) as db:
                    if not db.execute("select 1 from sqlite_master where type='table' and name='captures'").fetchone():
                        return original(name, school, root=OUT / 'capture-root', layout='flat')
        return original(name, school, root=root, layout=layout)

    P.data = route
    os.environ['CS_ATLAS_LABPAGE_LIVE_ONLY'] = '1'
    kit = la.Kit(school)
    extras = os.environ.get('LPCAP_EXTRA', '')
    os.environ['LPCAP_EXTRA'] = ':'.join(filter(None, [extras, str(original('labpage-audit-captures.sqlite', school))]))
    queue = list(OWN_URLS[rank]); seen = set()
    while queue and len(seen) < 4:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if c.execute('select status from source_reads where rank=? and url=?', (rank, url)).fetchone():
            continue
        try:
            cached, _ = kit.stored(kit.src_of(url))
            response = cached or kit.get(url, wb=False)
            status = str(response.get('status') or response.get('error') or 'unavailable')
            sha = response.get('sha256')
            entries = []
            if response.get('status') == 200 and response.get('content'):
                source = response.get('capture_url') or response.get('url') or url
                captured, entries = kit.pubx.extract(school, source, {})
                sha = captured.get('sha256')
                for entry in entries:
                    if entry.get('year') and 2016 <= entry['year'] <= 2026:
                        c.execute('insert or ignore into source_entries values(?,?,?,?)',
                                  (rank, url, sha, json.dumps(entry, ensure_ascii=False)))
                body = kit.lpcap.decode(response['content'])
                if kit.lpcap.kind_of(response['content'], response.get('content_type')) == 'html':
                    soup = BeautifulSoup(body, 'html.parser')
                    for a in soup.find_all('a', href=True):
                        label = a.get_text(' ', strip=True)
                        dest = urljoin(response.get('final_url') or url, a['href'])
                        if (re.search(r'^(?:full |all |selected |recent |research )?(?:publications?(?: list)?|papers|research papers|论文|发表论文|科研成果|论文成果)$', label, re.I)
                                and urlsplit(dest).hostname == urlsplit(url).hostname
                                and dest not in seen and dest not in queue):
                            queue.append(dest)
            detail = dict(entries=len(entries), response_error=response.get('error'), navigation=queue[:4])
        except Exception as exc:
            status, sha, detail = 'extraction_error', None, dict(error=type(exc).__name__)
        c.execute('insert or replace into source_reads values(?,?,?,?,?)', (rank, url, sha, status, json.dumps(detail)))
        c.commit()
        print(json.dumps(dict(rank=rank, school=school, url=url, status=status, **detail)), flush=True)


def primary(rank):
    """Recover original proceedings PDFs for previously verified missing-paper leads."""
    import labpage_audit as la
    from dblp_recover import page1_name_forms, page1_text, pdf_url, pdf_alternates
    from labpage_recover import page1_tie
    examples = json.loads((BASE / 'first50/recovery-candidates.json').read_text())
    example = next((r for r in examples if r['rank'] == rank), None)
    if example is None:
        return
    p = next(p for p in packets() if p['rank'] == rank)
    school = p['school']; original = P.data

    def route(name, school=None, root=None, layout=None):
        if name == 'labpage-audit-captures.sqlite':
            target = original(name, school, root=OUT / 'primary-capture-root', layout='flat')
            target.parent.mkdir(parents=True, exist_ok=True)
            return target
        return original(name, school, root=root, layout=layout)

    P.data = route
    os.environ['CS_ATLAS_LABPAGE_LIVE_ONLY'] = '1'
    kit = la.Kit(school)
    urls = []
    for source in example['sources']:
        if '/poster/' in source:
            continue
        pdf = pdf_url(source)
        if pdf:
            urls.append(pdf)
        urls.extend(pdf_alternates(source))
        if 'library.imaging.org/admin/apis/' in source:
            urls.append(source)
    # Original publisher URL for the 2023 datasets track, not the conference track.
    if rank == 44:
        urls.append('https://proceedings.neurips.cc/paper_files/paper/2023/file/604b9fa9e1c16284e6517d923cf9ff20-Paper-Datasets_and_Benchmarks.pdf')
    dest = OUT / 'primary'
    dest.mkdir(exist_ok=True)
    result_file = dest / f'{rank:02}.json'
    if result_file.exists():
        return
    attempts = []; accepted = None
    for url in dict.fromkeys(urls):
        cached, _ = kit.stored(kit.src_of(url))
        r = cached or kit.get(url, wb=False)
        body = r.get('content') or b''
        status = r.get('status') or r.get('error') or 'unavailable'
        observation = dict(url=url, status=status, error=r.get('error'))
        if status == 200 and not r.get('error') and body.startswith(b'%PDF'):
            sha = hashlib.sha256(body).hexdigest()
            filename = dest / (sha + '.pdf')
            if not filename.exists():
                filename.write_bytes(body)
            txt = page1_text(body)
            how, quotes, variant = page1_tie(txt, page1_name_forms(p['pi_record']['names']), re.compile(AFF[school], re.I), [norm_title(example['title'])])
            observation.update(sha256=sha, how=how, quotes=quotes, variant=variant)
            if how and how != 'title_not_on_page1':
                accepted = dict(url=url, pdf_sha256=sha, how=how, quotes=quotes, basis='page1_open',
                                dblp_key=next(r['key'] for r in p['shortlist']['candidates'] if norm_title(r['title']) == norm_title(example['title'])),
                                fetched_at=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),
                                source_file=str(filename))
        attempts.append(observation)
        if accepted:
            break
    value = dict(rank=rank, school=school, pi=p['pi'], title=example['title'], evidence=accepted, attempts=attempts)
    result_file.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(value, ensure_ascii=False), flush=True)


def owned_all():
    from concurrent.futures import ThreadPoolExecutor

    def one(rank):
        result = subprocess.run([str(P.PY), str(Path(__file__).resolve()), 'owned', '--rank', str(rank)], check=False)
        return dict(rank=rank, exit_code=result.returncode)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, range(1, 51)))
    (OUT / 'source-runs.json').write_text(json.dumps(results, indent=2) + '\n')
    if any(r['exit_code'] for r in results):
        raise RuntimeError('Some owned-CV collection cases failed; the remaining cases were still attempted')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=['index', 'analyze', 'dump', 'owned', 'owned-all', 'resolve', 'expand', 'emit', 'native', 'native-all', 'primary'])
    ap.add_argument('--rank', type=int)
    ap.add_argument('--school')
    args = ap.parse_args()
    if args.command == 'owned-all':
        owned_all()
        return
    if args.command == 'primary':
        primary(args.rank)
        return
    if args.command in {'native', 'native-all'}:
        native_school(args.school) if args.command == 'native' else native_all()
        return
    with database(source_worker=args.command == 'owned') as c:
        if args.command == 'owned':
            owned(c, args.rank)
        else:
            {'index': index, 'analyze': analyze, 'dump': dump_records, 'resolve': resolve, 'expand': expand, 'emit': emit}[args.command](c)


if __name__ == '__main__':
    main()
