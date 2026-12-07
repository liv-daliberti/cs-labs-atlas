"""Read-only complete retained cache search; diagnoses candidates, never absence or identity decisions."""
import collections
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import zlib

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
from pihier.common import norm_title, ndoi
import census_overrides as CO

q = W.P.SCRATCH / 'stage5-whu-source-20261207'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text())
pis = {x.get('pi', x.get('name')): x for x in read(W.P.data('pis.json', 'whu'))}
overrides = CO.section('whu')
zero_names = ['伍前红', '徐佑军', '李飞', '黄竞伟']
owned_names = ['刘峰', '应时', '陈珉', '田天']
publications = read(W.P.data('pi-publication-lists.json', 'whu'))
corpora, seals = [], []
for file in ['dblp-dump-persons-school.json.gz', 'dblp-dump-persons.json.gz']:
    p = W.P.data(file, 'whu')
    seals.append(dict(path=str(p), sha256=sha(p), bytes=p.stat().st_size))
    corpora.append(json.loads(gzip.decompress(p.read_bytes()))['persons'])
specs = {}
for name in zero_names + owned_names:
    pi = pis[name]
    person_scopes = {}
    if name in zero_names:
        for pid in pi.get('dblp') or []:
            bodies = [corpus[pid] for corpus in corpora if pid in corpus]
            assert bodies, (name, pid, 'Existing binding missing retained person scope; no negative inference.')
            person_scopes[pid] = bodies[0]
    pubs = [e for person in person_scopes.values() for e in person.get('pubs') or []] + publications.get(name, [])
    forms = list(pi.get('names') or []) + list(pi.get('latinAliases') or []) + list(overrides.get(name, {}).get('aliases') or [])
    forms += [re.sub(r' \d{4}$', '', n) for person in person_scopes.values() for n in person.get('names') or []]
    forms.append(name)
    forms = {re.sub(r'[^a-z\u4e00-\u9fff]', '', n.lower()) for n in forms}
    titles = {norm_title(e['title']) for e in pubs if e.get('title')}
    dois = {ndoi(e['doi']) for e in pubs if e.get('doi')}
    dois |= {ndoi(d) for e in pubs for d in e.get('dois') or []}
    specs[name] = dict(current_native_pi=pi, existing_overrides=overrides.get(name), retained_selected_person_scopes=person_scopes,
                       title_set=sorted(titles), doi_set=sorted(dois), existing_fullname_search_forms=sorted(forms),
                       literal_name_search=name in zero_names, matches=[])
source = W.P.data('openalex-sweep.sqlite', 'whu')
before = dict(bytes=source.stat().st_size, modified_ns=source.stat().st_mtime_ns)
c = sqlite3.connect('file:' + str(source) + '?mode=ro', uri=True)
pages, years = [], collections.Counter()
for year, page, body in c.execute('select year,page,body from pages order by year,page'):
    works = json.loads(zlib.decompress(body))
    if isinstance(works, dict):
        works = works['results']
    ph = hashlib.sha256(body).hexdigest()
    pages.append(dict(year=year, page=page, rows=len(works), compressed_sha256=ph))
    years[year] += len(works)
    for work in works:
        title, doi = norm_title(work.get('title') or ''), ndoi(work.get('doi') or '')
        for name, case in specs.items():
            tm, dm = title in case['title_set'], bool(doi) and doi in case['doi_set']
            positions = []
            if case['literal_name_search']:
                for i, auth in enumerate(work.get('authorships') or []):
                    names = [auth.get('raw_author_name') or '', (auth.get('author') or {}).get('display_name') or '']
                    if any(re.sub(r'[^a-z\u4e00-\u9fff]', '', n.lower()) in case['existing_fullname_search_forms'] for n in names):
                        positions.append(i)
            if tm or dm or positions:
                case['matches'].append(dict(source_page=dict(year=year, page=page, compressed_sha256=ph),
                    retained_title_match=tm, retained_doi_match=dm, exact_fullname_positions=positions, full_original_work=work))
c.close()
after = dict(bytes=source.stat().st_size, modified_ns=source.stat().st_mtime_ns)
assert before == after
result = dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], source=str(source), source_before=before,
              source_after=after, source_unchanged=True, all_pages=pages, actual_works=sum(years.values()),
              works_by_year=dict(years), bibliography_source_seals=seals, cases=specs,
              limits='Finite original raw/candidate inventory only. Existing bindings remain positive but are not newly recertified. No world/publication absence, namesake/cluster judgment, faculty span, no_identity/no_papers reason, source application or native/gate pass.',
              scientific_and_canonical_writes=[])
(q / 'eight-case-retained-raw-context-diagnostic.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(pages=len(pages), works=sum(years.values()), matches={n: len(v['matches']) for n, v in specs.items()}, unchanged=True), ensure_ascii=False))
