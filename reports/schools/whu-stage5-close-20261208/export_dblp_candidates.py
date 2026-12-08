"""Stream the pinned complete DBLP dump for unresolved WHU names; all results remain discovery only."""
import collections
import gzip
import hashlib
import html
import importlib.util
import itertools
import json
import os
from pathlib import Path
import re

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
from dblp_dump_persons import records, text, AUTH, ORC, DOI, URL, NOTE, TITLE, YEAR
from pypinyin import pinyin, Style

root = P.SCRATCH / 'whu-stage5-close-20261208'
out = root / ('complete-dblp-' + os.environ['SLURM_JOB_ID'])
out.mkdir()
originals = out / 'person-originals'
originals.mkdir()
index = json.loads((root / 'retained-inventory.json').read_text())
fold = lambda s: re.sub(r'[^a-z\u4e00-\u9fff]', '', re.sub(r' \d{4}$', '', s.lower()))
queries = {}
for name in index:
    variants = list(itertools.product(*pinyin(name, style=Style.NORMAL, heteronym=True)))
    queries[name] = {fold(name)} | {fold(''.join(p)) for p in variants} | {fold(''.join(p[1:] + p[:1])) for p in variants}
    for c in index[name]['candidate_pids']:
        queries[name].update(fold(n) for n in c['names'])
for source in json.loads((root / 'english-directory-sources.json').read_text()):
    for link in source['links']:
        f = fold(link['text'])
        for values in queries.values():
            if f in values:
                values.add(f)
wanted = set().union(*queries.values())
persons, publications = {}, collections.defaultdict(list)
count = 0
for typ, key, body in records():
    count += 1
    if typ == 'www' and key.startswith('homepages/'):
        names = [text(a) for _, a in AUTH.findall(body)]
        if any(fold(n) in wanted for n in names):
            pid = 'https://dblp.org/pid/' + key.split('/', 1)[1]
            notes, urls = NOTE.findall(body), [text(u) for u in URL.findall(body)]
            sha = hashlib.sha256(body.encode()).hexdigest()
            dest = originals / sha
            dest.write_bytes(body.encode())
            persons[pid] = dict(names=names, urls=urls, affiliations=[text(v) for t, v in notes if t == 'affiliation'],
                                disambiguation=any(t == 'disambiguation' for t, _ in notes),
                                orcid=sorted({m.group(1) for u in urls for m in [re.search(r'orcid.org/([0-9X-]{19})', u)] if m}),
                                record_key=key, record_sha256=sha, source_file=str(dest), dump=P.DBLP_DUMP_FILE)
    elif typ not in ('www', 'data'):
        authors = [(text(a), (ORC.search(attr) or [None, None])[1]) for attr, a in AUTH.findall(body)]
        hits = {fold(a) for a, _ in authors if fold(a) in wanted}
        if hits:
            title, year = TITLE.search(body), YEAR.search(body)
            rec = dict(key=key, type=typ, title=text(title.group(1)) if title else '', year=int(year.group(1)) if year else None,
                       dois=sorted({html.unescape(d).strip().lower() for d in DOI.findall(body)}),
                       authors=[list(a) for a in authors], record_sha256=hashlib.sha256(body.encode()).hexdigest())
            for name in hits:
                publications[name].append(rec)
    if count % 1000000 == 0:
        print('DBLP_RECORDS', count, 'persons', len(persons), 'matched author forms', len(publications), flush=True)
for person in persons.values():
    person['pubs'] = list({r['key']: r for n in person['names'] for r in publications.get(fold(n), [])}.values())
summary = {}
for name, variants in queries.items():
    candidates = {pid: p for pid, p in persons.items() if any(fold(n) in variants for n in p['names'])}
    path = out / (name + '.json.gz')
    path.write_bytes(gzip.compress(json.dumps(dict(person=name, discovery_queries=sorted(variants), persons=candidates), ensure_ascii=False).encode()))
    summary[name] = dict(path=str(path), candidates=len(candidates), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
receipt = dict(dump=P.DBLP_DUMP_FILE, complete_stream_records=count, cases=summary, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
               source_bindings_or_scientific_writes=[], status='Complete pinned-dump name query; candidates and homonyms only, no identity decision or absence conclusion.')
(out / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('COMPLETE_DBLP_EXPORT_FINISHED', out, {n: x['candidates'] for n, x in summary.items()}, flush=True)
