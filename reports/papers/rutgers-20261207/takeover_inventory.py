"""Export exact admitted links and an exhaustive, explicitly qualified gap queue."""
import collections
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
from pihier.common import ndoi
from pihier.periods import contains

OUT = Path(os.environ['RUTGERS_REPORT'])


def read_papers(path):
    with gzip.open(path, 'rt') as f:
        return [json.loads(line) for line in f if line.strip()]


def write_csv(name, rows, fields=None):
    with (OUT / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def paper_url(row):
    if row.get('doi'):
        return 'https://doi.org/' + ndoi(row['doi'])
    if row.get('landing'):
        return row['landing']
    if row.get('openalex') or row.get('oa'):
        return row.get('openalex') or row['oa']
    return 'https://dblp.org/rec/' + row['dblp'] if row.get('dblp') else ''


def main():
    pis = json.loads(P.data('pis.json', 'rutgers').read_text())
    native = read_papers(P.data('lab_papers.jsonl.gz', 'rutgers'))
    previous = read_papers(OUT / 'takeover-before' / 'lab_papers.jsonl.gz')
    previous_pis = json.loads((OUT / 'takeover-before' / 'pis.json').read_text())
    assert {p['pi'] for p in pis} == {p['pi'] for p in previous_pis} and len(pis) == 126
    assert json.loads(P.data('students.json', 'rutgers').read_text()) == json.loads((OUT / 'takeover-before' / 'students.json').read_text())
    assert read_papers(P.data('student_papers.jsonl.gz', 'rutgers')) == read_papers(OUT / 'takeover-before' / 'student_papers.jsonl.gz')
    by_pi = {p['pi']: p for p in pis}
    oa = {}
    doi = {}
    works = {}
    for row in native:
        for edition in [row] + row.get('editions', []):
            if edition.get('oa'):
                oa[(row['pi'], edition['oa'])] = row
            if edition.get('doi'):
                doi[(row['pi'], ndoi(edition['doi']))] = row
            if edition.get('work'):
                works[(row['pi'], edition['work'])] = row
    missing_previous = [r for r in previous if not ((r['pi'], r.get('oa')) in oa if r.get('oa') else (r['pi'], r.get('work')) in works)]
    assert not missing_previous, ('Previously admitted associations lost', missing_previous[:5])
    inventory = list(csv.DictReader((OUT / 'papers.csv').open()))
    states = collections.Counter()
    faculty = collections.defaultdict(collections.Counter)
    for row in inventory:
        pi = row['pi']
        match = oa.get((pi, row['openalex'])) or doi.get((pi, ndoi(row['doi']))) or works.get((pi, row['dblp']))
        reasons = []
        if match:
            state = 'admitted_native_or_retained_edition'
        else:
            state = 'unresolved_or_outside_rutgers_lab_scope'
            p = by_pi[pi]
            if row['affiliation_status'] != 'rutgers_authorship':
                reasons.append('rutgers_authorship_not_established_in_inventory')
            identity_ids = set(p.get('reviewedOpenAlex', []) + p.get('oaAuthorIds', []) + p.get('dblp', []))
            if row['author_id'] not in identity_ids and row['identity_status'] in {'proposed_openalex_identity', 'name_match_needs_review', 'unique_dblp_name_needs_review'}:
                reasons.append('source_identity_needs_individual_review')
            years = {x['year'] for x in p.get('listings', [])}
            if int(row['year']) not in years and not any(contains(q.get('start'), q.get('end'), row['year'], asof=q.get('asof')) == 'supported' for q in p.get('periods', [])):
                reasons.append('appointment_year_not_fully_supported_or_boundary_needs_exact_date')
            if not reasons:
                reasons.append('needs_exact_native_rejection_review_including_campus_genre_and_editions')
        row.update(native_status=state, diagnostic_flags='; '.join(reasons),
                   paper_url=paper_url(row),
                   admitted_native_id=(match.get('oa') or match.get('work') or '') if match else '')
        states[state] += 1
        faculty[pi][state] += 1
        for reason in reasons:
            faculty[pi][reason] += 1
    write_csv('takeover-paper-inventory.csv', inventory)
    admitted = []
    for row in sorted(native, key=lambda r: (r['pi'], -r['year'], r['title'])):
        admitted.append(dict(pi=row['pi'], year=row['year'], date=row.get('date'), title=row['title'], doi=row.get('doi'),
                             openalex=row.get('oa'), work=row.get('work'), paper_url=paper_url(row),
                             identity=row.get('identity'), appointment=json.dumps(row.get('appointment'), ensure_ascii=False)))
    write_csv('takeover-papers-admitted.csv', admitted)
    previous_counts = collections.Counter(r['pi'] for r in previous)
    counts = collections.Counter(r['pi'] for r in native)
    fields = ['pi', 'previous_native_links', 'native_links', 'additional_links', 'inventory_associations',
              'admitted_inventory_associations', 'unresolved_inventory_associations', 'appointment_diagnostic', 'identity_diagnostic', 'affiliation_diagnostic']
    labs = [dict(pi=p['pi'], previous_native_links=previous_counts[p['pi']], native_links=counts[p['pi']],
                 additional_links=counts[p['pi']] - previous_counts[p['pi']], inventory_associations=sum(faculty[p['pi']][k] for k in states),
                 admitted_inventory_associations=faculty[p['pi']]['admitted_native_or_retained_edition'],
                 unresolved_inventory_associations=faculty[p['pi']]['unresolved_or_outside_rutgers_lab_scope'],
                 appointment_diagnostic=faculty[p['pi']]['appointment_year_not_fully_supported_or_boundary_needs_exact_date'],
                 identity_diagnostic=faculty[p['pi']]['source_identity_needs_individual_review'],
                 affiliation_diagnostic=faculty[p['pi']]['rutgers_authorship_not_established_in_inventory']) for p in sorted(pis, key=lambda p: p['pi'])]
    write_csv('takeover-faculty-gaps.csv', labs, fields)
    summary = dict(school='rutgers', faculty=len(pis), previous_native_links=len(previous), native_links=len(native),
                   additional_links=len(native) - len(previous), previous_links_preserved=True, students_preserved=True,
                   labs_with_papers=sum(bool(counts[p['pi']]) for p in pis),
                   remaining_empty_labs=[p['pi'] for p in pis if not counts[p['pi']]],
                   inventory_associations=len(inventory), inventory_statuses=dict(states),
                   links_by_year={y: sum(r['year'] == y for r in native) for y in range(2016, 2027)},
                   native_sha256=hashlib.sha256(P.data('lab_papers.jsonl.gz', 'rutgers').read_bytes()).hexdigest(),
                   code_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),
                   diagnostic_limit='Inventory flags prioritize follow-up; they are not exact builder rejection transcripts. Complete global paper recall is not certified.')
    (OUT / 'takeover-result.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
