"""Export source-bound bibliographies separately from provisional school links."""
import collections
import csv
import gzip
import json
import os
import re
import unicodedata
from pathlib import Path
import atlas_paths as P
from pihier.common import ndoi, norm_title
from pihier.papers import not_a_paper

out = Path(os.environ['CISPA_REPORT'])
target = Path(os.environ['CISPA_EXPORT_DIR'])
labs = target / 'linked-labs'
labs.mkdir(parents=True, exist_ok=True)
pis = json.loads(P.data('pis.json', 'cispa').read_text())
original = json.loads((out / 'before-pis.json').read_text())
bindings = json.loads(P.data('identity-bindings-school.json', 'cispa').read_text())
inventory = Path(os.environ.get('CISPA_INVENTORY_ROOT') or out)
persons = json.load(gzip.open(inventory / 'dblp-persons.json.gz', 'rt'))['persons']
with gzip.open(P.data('lab_papers.jsonl.gz', 'cispa'), 'rt') as stream:
    native = [json.loads(line) for line in stream if line.strip()]
rows = {}


def add(pi, title, year, doi, url, source, source_url, work=''):
    if not title or not year or not 2016 <= int(year) <= 2026 or not url:
        return
    doi = ndoi(doi)
    key = pi, doi, norm_title(title), int(year)
    row = rows.setdefault(key, dict(pi=pi, title=title, year=int(year), doi=doi, paper_url=url,
                                   source_basis=[], source_urls=[], native_work_ids=[]))
    for value, field in [(source, 'source_basis'), (source_url, 'source_urls'), (work, 'native_work_ids')]:
        if value and value not in row[field]:
            row[field].append(value)


for pi in pis:
    name = pi['pi']
    for pid in bindings.get(name, {}).get('dblp', []):
        assert pid in persons, (name, pid)
        for pub in persons[pid]['pubs']:
            if pub['type'] not in {'article', 'inproceedings', 'incollection', 'book'}:
                continue
            doi = next(iter(pub.get('dois', [])), '')
            if not_a_paper(dict(title=pub['title'], year=pub.get('year'), doi=doi, type=pub['type'])):
                continue
            add(name, pub['title'], pub.get('year'), doi, 'https://dblp.org/rec/' + pub['key'],
                'source_bound_author_bibliography_school_affiliation_not_asserted', pid)
for row in native:
    doi = ndoi(row.get('doi'))
    add(row['pi'], row['title'], row.get('year'), doi,
        'https://doi.org/' + doi if doi else row.get('paper_url') or row.get('oa') or row.get('work'),
        'provisional_native_school_link', row.get('oa') or row.get('work'), row.get('work') or row.get('oa'))
variants = collections.defaultdict(set)
for key, row in rows.items():
    if row['doi']:
        variants[(row['pi'], row['doi'])].add(key)
for row in rows.values():
    row['metadata_conflict'] = bool(row['doi'] and len(variants[(row['pi'], row['doi'])]) > 1)
fields = ['pi', 'year', 'title', 'doi', 'paper_url', 'metadata_conflict', 'source_basis', 'source_urls', 'native_work_ids']
ordered = sorted(rows.values(), key=lambda r: (r['pi'].casefold(), -r['year'], r['title']))
for filename, selected in [('faculty-bibliography.csv', ordered), ('native-lab-papers.csv', [r for r in ordered if r['native_work_ids']])]:
    with (target / filename).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in selected:
            writer.writerow({k: '; '.join(row[k]) if isinstance(row[k], list) else row[k] for k in fields})


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()).strip('-')


by_pi = collections.defaultdict(list)
for row in ordered:
    by_pi[row['pi']].append(row)
counts = collections.Counter(row['pi'] for row in native)
alias = {'Georgeta-Cristina Gârbacea': 'Cristina Garbacea'}
index = ['# CISPA: papers by lab', '',
         '2016–2026 source bibliographies and provisional native school links. Global bibliographies do not establish CISPA affiliation or appointment years. Metadata variants are retained and flagged; counts are citation records.', '',
         '| Original record | Canonical PI | Source citations | Provisional native links |', '| --- | --- | ---: | ---: |']
for frame in sorted(original, key=lambda p: p['pi'].casefold()):
    name = alias.get(frame['pi'], frame['pi'])
    index.append(f"| [{frame['pi']}](linked-labs/{slug(frame['pi'])}.md) | {name} | {len(by_pi[name])} | {counts[name]} |")
    lines = ['# ' + frame['pi'], '', 'Canonical PI: ' + name + '.', '',
             'Source-bound author citations; school affiliation and appointment years require separate evidence. Native rows remain provisional.', '']
    if frame['pi'] in alias:
        lines += ['This exact official-profile alias shares the same lab bibliography.', '']
    for row in by_pi[name]:
        title = row['title'].replace('[', '\\[').replace(']', '\\]')
        note = ' [metadata conflict retained]' if row['metadata_conflict'] else ''
        lines.append(f"- {row['year']}: [{title}]({row['paper_url']}){note}")
    if not by_pi[name]:
        lines.append('Source attribution remains open; zero records here does not establish no papers.')
    (labs / (slug(frame['pi']) + '.md')).write_text('\n'.join(lines) + '\n')
(target / 'all-labs.md').write_text('\n'.join(index) + '\n')
summary = dict(original_frames=len(original), canonical_pis=len(pis), citation_records=len(rows),
               frames_with_source_records=sum(bool(by_pi[alias.get(p['pi'], p['pi'])]) for p in original),
               provisional_native_links=len(native), provisional_native_labs=len(counts),
               source_research_open=[p['pi'] for p in pis if not by_pi[p['pi']]])
(target / 'bibliography-export-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(summary), flush=True)
