"""Retain complete independently owned bibliographies, including unindexed papers."""
import collections
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

from pihier.common import ndoi, norm_title
from pihier.papers import not_a_paper

OUT = Path(os.environ['RUTGERS_REPORT'])


def main():
    decisions = json.loads((OUT / 'review-decisions.json').read_text())
    people = json.load(gzip.open(OUT / 'dblp-persons.json.gz', 'rt'))['persons']
    def load(name):
        return list(csv.DictReader((OUT / name).open()))
    def save(name, rows):
        with (OUT / name).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    inventory, sources = load('papers.csv'), load('source-paper-records.csv')
    for name, profiles in decisions['owned_bibliographies'].items():
        for pid, evidence in profiles.items():
            for pub in people[pid]['pubs']:
                if evidence.get('publication_keys') and pub['key'] not in evidence['publication_keys']:
                    continue
                year = pub.get('year')
                typ = {'article': 'article', 'inproceedings': 'conference-paper', 'incollection': 'book-chapter', 'book': 'book'}.get(pub['type'])
                if not year or not 2016 <= year <= 2026 or not typ:
                    continue
                doi = next(iter(pub['dois']), '')
                sha = hashlib.sha256(json.dumps(pub, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                row = {k: '' for k in inventory[0]}
                row.update(pi=name, year=str(year), title=pub['title'], doi=doi, dblp='https://dblp.org/rec/' + pub['key'], type=typ,
                           landing='https://doi.org/' + doi if doi else 'https://dblp.org/rec/' + pub['key'], pdf_urls='[]',
                           identity_status='owned_bibliography_reviewed', affiliation_status='not_asserted_by_bibliography',
                           appointment_status='needs_period_review', native='False', author_id=pid, raw_affiliations='[]',
                           byline=json.dumps([a[0] for a in pub['authors']]), source='official DBLP dump; primary-owned bibliography',
                           source_sha256=sha, source_evidence=json.dumps([dict(source='official DBLP dump; primary-owned bibliography', source_sha256=sha, dblp='https://dblp.org/rec/' + pub['key'], primary=evidence)]))
                if not_a_paper(row):
                    continue
                if not any(s['pi'] == name and s['dblp'] == row['dblp'] for s in sources):
                    sources.append(row)
                matched = [r for r in inventory if r['pi'] == name and ((doi and ndoi(r['doi']) == ndoi(doi)) or r['dblp'] == row['dblp'] or (r['year'] == str(year) and norm_title(r['title']) == norm_title(row['title'])))]
                if not matched:
                    inventory.append(row)
    inventory.sort(key=lambda r: (r['pi'].lower(), -int(r['year']), r['title']))
    save('papers.csv', inventory)
    save('source-paper-records.csv', sources)
    summary = load('lab-summary.csv')
    for row in summary:
        papers = [p for p in inventory if p['pi'] == row['pi']]
        row['recovered_records'] = len(papers)
        row['rutgers_authorship_records'] = sum(p['affiliation_status'] == 'rutgers_authorship' for p in papers)
        row['first_year'] = min((int(p['year']) for p in papers), default='')
        row['last_year'] = max((int(p['year']) for p in papers), default='')
        if papers and row['status'] == 'no_records_found_in_sources':
            row['status'] = 'source_candidates_reviewed'
    save('lab-summary.csv', summary)
    receipt = json.loads((OUT / 'receipt.json').read_text())
    receipt.update(pi_paper_records=len(inventory), source_records=len(sources), labs_with_records=sum(bool(int(r['recovered_records'])) for r in summary),
                   labs_without_records=[r['pi'] for r in summary if not int(r['recovered_records'])],
                   distinct_bibliographic_keys=len({r['doi'] or r['openalex'] or r['dblp'] for r in inventory}),
                   identity_statuses=dict(collections.Counter(r['identity_status'] for r in inventory)))
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
    print('Owned bibliography enrichment', len(inventory), 'associations across', receipt['labs_with_records'], 'PIs')


if __name__ == '__main__':
    main()
