"""Export source-linked professor bibliographies separately from BU attribution."""
import collections
import csv
import gzip
import hashlib
import json
import re
import sqlite3
import zlib
from pathlib import Path

import atlas_paths as P
from pihier.papers import not_a_paper


def title_key(title):
    return re.sub(r'\W+', '', title.casefold())


def citation_key(title, year, doi):
    if doi:
        return 'doi:' + re.sub(r'^https?://(?:dx\.)?doi.org/', '', doi.lower())
    return f'title:{year}:' + title_key(title)


def main():
    school = 'bu'
    out = Path(__file__).resolve().parent
    pis = json.loads(P.data('pis.json', school).read_text())
    with gzip.open(P.data('dblp-dump-persons-school.json.gz', school), 'rt') as stream:
        dump = json.load(stream)
    with gzip.open(P.data('lab_papers.jsonl.gz', school), 'rt') as stream:
        attributed = [json.loads(line) for line in stream]
    by_pi = {p['pi']: {} for p in pis}
    by_author = collections.defaultdict(set)
    excluded_nonpapers = collections.Counter()

    def add(pi, title, year, doi, url, source, bu=False):
        if not title or not 2016 <= (year or 0) <= 2026:
            return
        key = citation_key(title, year, doi)
        rec = by_pi[pi].setdefault(key, dict(pi=pi, title=title, year=year,
                                            doi=doi or '', url=url, sources=[], source_records=[], bu_attributed=False))
        if source not in rec['sources']:
            rec['sources'].append(source)
        original = dict(url=url, source=source, year=year, doi=doi or '')
        if original not in rec['source_records']:
            rec['source_records'].append(original)
        if doi and not rec['doi']:
            rec['doi'] = doi
        if bu:
            rec['bu_attributed'] = True
            rec['url'] = url

    for p in pis:
        pi = p['pi']
        for pid in p.get('dblp') or []:
            person = dump['persons'].get(pid)
            if not person:
                continue
            for work in person.get('pubs') or []:
                if work.get('type') not in {'article', 'inproceedings', 'incollection'}:
                    continue
                # DBLP's CoRR entries are retained, identified by their record URL.
                doi = next(iter(work.get('dois') or []), '')
                view = dict(title=work.get('title'), venue=work.get('venue') or work.get('booktitle') or work.get('journal'),
                            type='conference-paper' if work.get('type') == 'inproceedings' else work.get('type'),
                            doi=doi, byline=list(work.get('authors') or []))
                if reason := not_a_paper(view):
                    excluded_nonpapers['DBLP:' + reason] += 1
                    continue
                add(pi, work.get('title'), work.get('year'), doi,
                    'https://dblp.org/rec/' + work['key'], 'DBLP:' + pid)
        blocked = set(p.get('notOpenAlex') or []) | set(p.get('mixedOpenAlex') or [])
        for aid in set(p.get('reviewedOpenAlex') or []) | set(p.get('oaAuthorIds') or []):
            if aid not in blocked:
                by_author[aid].add(pi)
    path = P.data('pi-works.sqlite', school)
    if path.exists():
        with sqlite3.connect(f'file:{path}?mode=ro', uri=True) as db:
            for body, in db.execute('select body from works'):
                work = json.loads(zlib.decompress(body))
                if work.get('type') not in {'article', 'preprint', 'proceedings-article', 'book-chapter', 'review', 'letter'}:
                    continue
                venue = ((work.get('primary_location') or {}).get('source') or {}).get('display_name')
                view = dict(title=work.get('title'), venue=venue, type=work.get('type'), doi=work.get('doi'),
                            byline=[(a.get('author') or {}).get('display_name') for a in work.get('authorships') or []])
                if reason := not_a_paper(view):
                    excluded_nonpapers['OpenAlex:' + reason] += 1
                    continue
                for a in work.get('authorships') or []:
                    aid = (a.get('author') or {}).get('id')
                    for pi in by_author.get(aid, []):
                        add(pi, work.get('title'), work.get('publication_year'), work.get('doi'),
                            work['id'], 'OpenAlex:' + aid)
    for work in attributed:
        add(work['pi'], work['title'], work.get('year'), work.get('doi'),
            work.get('landing') or work['oa'], 'BU native attributed inventory', bu=True)
    directory = out / 'professors'
    directory.mkdir(exist_ok=True)
    fields = ['pi', 'title', 'year', 'doi', 'url', 'bu_attributed', 'sources', 'source_records']
    all_rows = []
    index = ['# Boston University professor bibliographies', '',
             '2016–2026 source-linked records for each of the 177 distinct professors. '
             'The broader bibliography includes work before or after a BU appointment and records with unconfirmed institutional attribution. '
             'The BU column counts only the separate native BU-attributed inventory. '
             'The native paper-kind rules exclude identified nonpapers. These database and owned-source searches do not establish exhaustive publication coverage.', '',
             '[All professor–paper associations (CSV)](professor-papers.csv) · '
             '[BU attribution evidence](papers-by-lab.md)', '',
             '| Professor | Bibliography records | BU-attributed records |', '|---|---:|---:|']
    for pi in sorted(by_pi, key=str.casefold):
        records = sorted(by_pi[pi].values(), key=lambda r: (-r['year'], r['title']))
        slug = re.sub(r'[^a-z0-9]+', '-', pi.lower()).strip('-')
        links = sum(r['bu_attributed'] for r in records)
        index.append(f'| [{pi}](professors/{slug}.md) | {len(records)} | {links} |')
        lines = [f'# {pi}', '', f'{len(records)} source-linked bibliography records; {links} BU-attributed records.', '',
                 'Study window: 2016–2026. Broader records may predate or follow the BU appointment. '
                 'A database association alone does not prove the professor’s BU affiliation on that paper.', '']
        if not records:
            lines += ['No in-window records found in these retained searches. This does not establish an absence of publications.', '']
        for rec in records:
            title = rec['title'].replace('[', r'\[').replace(']', r'\]')
            label = 'BU attributed' if rec['bu_attributed'] else 'broader bibliography'
            lines.append(f'- {rec["year"]}: [{title}]({rec["url"]}) — {label}')
        (directory / f'{slug}.md').write_text('\n'.join(lines) + '\n')
        all_rows.extend(records)
    with (out / 'professor-papers.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for rec in all_rows:
            writer.writerow(dict(rec, sources=json.dumps(rec['sources'], ensure_ascii=False),
                                 source_records=json.dumps(rec['source_records'], ensure_ascii=False)))
    (out / 'professor-papers.md').write_text('\n'.join(index) + '\n')
    manifest = dict(excluded_nonpaper_source_observations=dict(sorted(excluded_nonpapers.items())), professors=len(pis), professor_paper_associations=len(all_rows),
                    distinct_title_records=len({title_key(r['title']) for r in all_rows}),
                    professors_with_records=sum(bool(v) for v in by_pi.values()),
                    professors_without_records=[k for k, v in by_pi.items() if not v],
                    original_sources={n: dict(path=str(P.data(n, school)), sha256=hashlib.sha256(P.data(n, school).read_bytes()).hexdigest())
                                      for n in ['pis.json', 'dblp-dump-persons-school.json.gz', 'pi-works.sqlite', 'lab_papers.jsonl.gz']})
    (out / 'bibliography-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'original_sources'}))


if __name__ == '__main__':
    main()
