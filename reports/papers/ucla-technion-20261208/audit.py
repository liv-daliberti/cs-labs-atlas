"""Compare native lab papers with full DBLP bibliographies; never admit papers.

Run in the desired routed school environment:
PYTHONPATH=tools python reports/papers/ucla-technion-20261208/audit.py SCHOOL --out DIR
"""
import argparse
import collections
import csv
import datetime
import gzip
import hashlib
import json
from pathlib import Path

import atlas_paths as P
from pi_hierarchy import ndoi, norm_title
from pihier.periods import contains
from pihier.common import TODAY


def read(path, fallback):
    if not path.exists():
        return fallback
    if path.suffix == '.gz':
        with gzip.open(path, 'rt') as stream:
            return json.load(stream)
    return json.loads(path.read_text())


def audit(school, out):
    pis_path = P.data('pis.json', school)
    papers_path = P.data('lab_papers.jsonl.gz', school)
    persons_path = P.data('dblp-dump-persons-school.json.gz', school)
    persons = read(P.data('dblp-dump-persons.json.gz'), {}).get('persons', {})
    persons.update(read(persons_path, {}).get('persons', {}))
    pis = read(pis_path, [])
    mine = collections.defaultdict(list)
    with gzip.open(papers_path, 'rt') as stream:
        for line in stream:
            row = json.loads(line)
            mine[row['pi']].append(row)
    labs, gaps = [], []
    unique = set()
    for pi in pis:
        name = pi['pi']
        homepages = sorted({u for pid in pi.get('dblp', []) for u in persons.get(pid, {}).get('urls', []) if 'orcid.org' not in u})
        papers = mine[name]
        unique.update(str(p.get('oa') or p.get('work') or p.get('id') or ndoi(p.get('doi')) or norm_title(p.get('title'))) for p in papers)
        dois = {ndoi(p.get('doi')) for p in papers if p.get('doi')}
        titles = {norm_title(p.get('title')) for p in papers if p.get('title')}
        years = {int(x['year']) for x in pi.get('listings', []) if x.get('year')}
        records = {}
        extracted_pids = []
        for pid in pi.get('dblp', []):
            if pid in persons:
                extracted_pids.append(pid)
            for rec in persons.get(pid, {}).get('pubs', []):
                if rec.get('key'):
                    records[rec['key']] = rec
        counts = collections.Counter()
        for key, rec in records.items():
            year = rec.get('year')
            if not year or not 2016 <= int(year) <= 2026:
                continue
            if rec.get('type') not in ('article', 'inproceedings', 'incollection', 'book'):
                continue
            if key.startswith('journals/corr/'):
                counts['preprint_records'] += 1
                continue
            counts['published_records_window'] += 1
            supported = int(year) in years or any(contains(x.get('start'), x.get('end'), str(year), x.get('asof') or TODAY) == 'supported' for x in pi.get('periods', []))
            have = bool(dois.intersection(ndoi(d) for d in rec.get('dois', []) if d)) or norm_title(rec.get('title')) in titles
            if have:
                counts['matched_records'] += 1
            else:
                reason = 'needs_affiliation_or_metadata_review' if supported else 'appointment_year_unresolved_or_outside'
                counts[reason] += 1
                gaps.append(dict(school=school, pi=name, dblp_key=key, title=rec.get('title'), year=year,
                                 dois=rec.get('dois', []), reason=reason))
        labs.append(dict(school=school, pi=name, lab_papers=len(papers),
                         aliases=pi.get('names', []), lab_url=(pi.get('lab') or {}).get('url'), source_homepages=homepages,
                         paper_years=sorted({p.get('year') or p.get('publication_year') for p in papers if p.get('year') or p.get('publication_year')}),
                         dblp_pids=pi.get('dblp', []), full_dblp_pids_extracted=extracted_pids,
                         orcids=pi.get('orcid', []), reviewed_openalex=pi.get('reviewedOpenAlex', []),
                         listing_years=sorted(years), bibliography_counts=dict(counts),
                         next_step=('resolve_author_identity' if not any(pi.get(k) for k in ('dblp', 'orcid', 'reviewedOpenAlex'))
                                    else 'collect_full_dblp_records' if set(pi.get('dblp', [])) - set(extracted_pids)
                                    else 'resolve_known_bibliography_gaps' if any(g['pi'] == name for g in gaps)
                                    else 'check_primary_publication_list')))
    out.mkdir(parents=True, exist_ok=True)
    summary = dict(school=school, measured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), labs=len(labs),
                   labs_with_papers=sum(bool(x['lab_papers']) for x in labs), lab_paper_links=sum(x['lab_papers'] for x in labs),
                   unique_papers=len(unique), labs_with_dblp=sum(bool(x['dblp_pids']) for x in labs),
                   labs_with_full_dblp=sum(bool(x['full_dblp_pids_extracted']) for x in labs),
                   known_gap_records=len(gaps), gap_reasons=dict(collections.Counter(g['reason'] for g in gaps)),
                   next_steps=dict(collections.Counter(x['next_step'] for x in labs)),
                   source_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (pis_path, papers_path, persons_path) if p.exists()},
                   interpretation='DBLP gaps are candidates, not automatically school papers. No lab is certified complete. Appointment gaps are not evidence that a paper belongs to another school.')
    (out / f'{school}-labs.json').write_text(json.dumps(labs, ensure_ascii=False, indent=2) + '\n')
    with gzip.open(out / f'{school}-gaps.jsonl.gz', 'wt') as stream:
        for row in gaps:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    (out / f'{school}-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    with (out / f'{school}-labs.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['pi', 'lab_papers', 'dblp_pids', 'full_dblp_pids_extracted', 'published_records_window', 'matched_records', 'affiliation_or_metadata_gaps', 'appointment_gaps', 'next_step'])
        for row in sorted(labs, key=lambda x: (x['lab_papers'], x['pi'])):
            c = row['bibliography_counts']
            writer.writerow([row['pi'], row['lab_papers'], ';'.join(row['dblp_pids']), ';'.join(row['full_dblp_pids_extracted']), c.get('published_records_window', 0), c.get('matched_records', 0), c.get('needs_affiliation_or_metadata_review', 0), c.get('appointment_year_unresolved_or_outside', 0), row['next_step']])
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['ucla', 'technion'])
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    audit(args.school, args.out)
