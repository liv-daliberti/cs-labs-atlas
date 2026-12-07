"""Reconcile full author queries with reviewed official DBLP bibliographies."""
import collections
import csv
import gzip
import hashlib
import json
import os
import re
from pathlib import Path

from dblp_dump_pages import page_count
from pihier.common import ndoi, norm_title
from pihier.papers import not_a_paper

OUT = Path(os.environ['USC_REPORT'])


def main():
    pis = json.loads((OUT / 'query-targets.json').read_text())
    people = json.load(gzip.open(OUT / 'dblp-persons.json.gz', 'rt'))['persons']
    pages = json.load(gzip.open(OUT / 'integration-dblp-xml.json.gz', 'rt'))['pages']
    rows = list(csv.DictReader((OUT / 'faculty-bibliography-2016-2026.csv').open()))
    by_doi = collections.defaultdict(list)
    by_title = collections.defaultdict(list)
    for r in rows:
        r.update(owned_list_source_url='',owned_list_sha256='',owned_list_paper_urls='',dblp='', source_kind='reviewed-author OpenAlex API', dblp_source_sha256='')
        if r['doi']:
            by_doi[(r['pi'], ndoi(r['doi']))].append(r)
        by_title[(r['pi'], norm_title(r['title']), int(r['year']))].append(r)
    added = 0
    linked = 0
    for p in pis:
        for pid in p.get('dblp', [])+(['primary-owned-selected-publications']if p.get('supplemental_owned_publications')else[]):
            for pub in (p['supplemental_owned_publications']if pid=='primary-owned-selected-publications'else people.get(pid, {}).get('pubs', [])):
                y = pub.get('year')
                if not y or not 2016 <= y <= 2026:
                    continue
                typ = {'article': 'article', 'inproceedings': 'conference-paper', 'incollection': 'book-chapter', 'book': 'book'}.get(pub['type'])
                if not typ:
                    continue
                if pub['key'].startswith('journals/corr/'):
                    typ = 'preprint'
                doi = next(iter(pub.get('dois', [])), '')
                row = dict(owned_list_source_url='',owned_list_sha256='',owned_list_paper_urls='',pi=p['pi'], year=str(y), publication_date='', title=pub['title'], doi=ndoi(doi), openalex='',
                           paper_url='https://doi.org/' + ndoi(doi) if doi else 'https://dblp.org/rec/' + pub['key'], pdf_urls='[]', venue='', type=typ,
                           author_ids=json.dumps([pid]if pid.startswith('https://')else[]), raw_affiliations='[]', source_sha256='',
                           scope='Faculty bibliography across all affiliations; USC lab admission is separately evidenced',
                           dblp='https://dblp.org/rec/' + pub['key'], source_kind='official DBLP dump; existing native PI bibliography identity',
                           dblp_source_sha256=hashlib.sha256(json.dumps(pub, sort_keys=True, ensure_ascii=False).encode()).hexdigest())
                page_range = str(pages.get(pub['key']) or '')
                if pid=='primary-owned-selected-publications':row['source_kind']='Primary CV title-verified individual publication; mixed source DBLP profile remains unbound'
                if not_a_paper(dict(row, byline=[a[0] for a in pub['authors']]), pages=page_count(page_range),
                               bare=bool(re.fullmatch(r'\d+', page_range))):
                    continue
                matches = by_doi.get((p['pi'], row['doi']), []) if row['doi'] else []
                if not matches:
                    matches = by_title.get((p['pi'], norm_title(row['title']), y), [])
                if matches:
                    for match in matches:
                        ids = set(filter(None, match['dblp'].split('; ')))
                        ids.add(row['dblp'])
                        match['dblp'] = '; '.join(sorted(ids))
                        hashes = set(filter(None, match['dblp_source_sha256'].split('; ')))
                        hashes.add(row['dblp_source_sha256'])
                        match['dblp_source_sha256'] = '; '.join(sorted(hashes))
                        match['source_kind'] = 'reviewed-author OpenAlex API + official DBLP bibliography'
                    linked += 1
                else:
                    rows.append(row)
                    if row['doi']:
                        by_doi[(p['pi'], row['doi'])].append(row)
                    by_title[(p['pi'], norm_title(row['title']), y)].append(row)
                    added += 1
    owned_added=0;owned_matched=0
    primary=OUT/'owned-list-publications.csv'
    if primary.exists():
        for citation in csv.DictReader(primary.open()):
            year=int(citation['year']);doi=ndoi(citation['doi']);key=(citation['pi'],norm_title(citation['title']),year)
            matches=by_doi.get((citation['pi'],doi),[])if doi else[]
            if not matches:matches=by_title.get(key,[])
            if matches:
                for match in matches:
                    match['owned_list_source_url']=citation['source_url']
                    match['owned_list_sha256']=citation['source_sha256']
                    match['owned_list_paper_urls']='; '.join(sorted(set(filter(None,match['owned_list_paper_urls'].split('; ')+[citation['paper_url']]))))
                owned_matched+=1;continue
            row={k:''for k in rows[0]}
            row.update(pi=citation['pi'],year=str(year),title=citation['title'],doi=doi,paper_url=citation['paper_url'],type=citation['type'],venue=citation['venue'],pdf_urls='[]',author_ids='[]',raw_affiliations='[]',source_sha256=citation['source_sha256'],owned_list_source_url=citation['source_url'],owned_list_sha256=citation['source_sha256'],owned_list_paper_urls=citation['paper_url'],scope='Independently owned faculty bibliography; USC lab affiliation and appointment unverified.',source_kind='Primary owned publication list; explicit named author, publication year and paper link')
            why=not_a_paper(dict(row,byline=[citation['pi']]))
            assert not why,('Primary citation requires separate genre review',citation['title'],why)
            rows.append(row);by_title[key].append(row)
            if doi:by_doi[(citation['pi'],doi)].append(row)
            owned_added+=1
    rows.sort(key=lambda r: (r['pi'], -int(r['year']), r['title']))
    fields = list(rows[0])
    with (OUT / 'faculty-bibliography-combined-2016-2026.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    counts = collections.Counter(r['pi'] for r in rows)
    api = json.loads((OUT / 'takeover-bibliography-result.json').read_text())
    summary = dict(faculty=len(pis), faculty_with_records=len(counts), author_queries_exhausted=api['author_queries_exhausted'],
                   openalex_bibliography_records=api['faculty_paper_links'], dblp_only_additions=added, dblp_matches=linked,owned_list_additions=owned_added,owned_list_matches=owned_matched,
                   combined_faculty_bibliography_records=len(rows),
                   distinct_bibliographic_identifiers=len({r['doi'] or r['openalex'] or r['dblp'] or r['paper_url'] for r in rows}),
                   records_by_year={str(y): sum(int(r['year']) == y for r in rows) for y in range(2016, 2027)},
                   records_by_faculty=dict(sorted(counts.items())),
                   scope='All affiliations for the listed faculty. Bibliographic editions may remain separate; only native USC lab links satisfy the separate affiliation and appointment admission rules.',
                   completeness='Recorded author query exhaustion is reported above, and every in-window paper-type publication in the bound official DBLP profiles inspected. Source coverage is not a guarantee of complete real-world recall.')
    (OUT / 'takeover-combined-bibliography-result.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k not in ['records_by_faculty']}, indent=2), flush=True)


if __name__ == '__main__':
    main()
