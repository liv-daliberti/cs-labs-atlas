"""Collect full-window reviewed-author bibliographies with restartable PI checkpoints."""
import collections
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

import oa_api
from pihier.common import NOT_PAPERS, TODAY, ndoi, norm_title, work_sha
from pihier.names import Name
from pihier.papers import not_a_paper

OUT = Path(os.environ['USC_REPORT'])


def save_checkpoint(path, doc):
    temporary = path.with_suffix('.tmp')
    with gzip.open(temporary, 'wt') as f:
        json.dump(doc, f, ensure_ascii=False)
    temporary.replace(path)


def main():
    pis = json.loads((OUT / 'query-targets.json').read_text())
    checkpoints = OUT / 'takeover-author-responses'
    checkpoints.mkdir(exist_ok=True)
    client = oa_api.Client(cap=650, floor=3000, kind='usc-takeover-full-author-bibliographies')
    receipts = []
    all_rows = []
    for p in pis:
        path = checkpoints / (hashlib.sha256(p['pi'].encode()).hexdigest()[:20] + '.json.gz')
        if path.exists():
            with gzip.open(path, 'rt') as f:
                doc = json.load(f)
        else:
            rejected = set(p.get('notOpenAlex', []) + p.get('mixedOpenAlex', []))
            ids = sorted(set(p.get('reviewedOpenAlex', [])) - rejected)
            orcids = sorted({x.rsplit('/', 1)[-1] for x in p.get('orcid', [])})
            doc = dict(pi=p['pi'], ids=ids, orcids=orcids, cursor='*', records={}, status='pending')
        wanted=sorted(set(p.get('reviewedOpenAlex',[]))-set(p.get('notOpenAlex',[])+p.get('mixedOpenAlex',[])))
        if sorted(doc['ids'])!=wanted:
            doc.update(ids=wanted,cursor='*',status='pending')
        if doc['status'] not in ['complete', 'no_reviewed_query_identity']:
            if not doc['ids'] and not doc['orcids']:
                doc['status'] = 'no_reviewed_query_identity'
            else:
                filt = ('author.id:' + '|'.join(x.rsplit('/', 1)[-1] for x in doc['ids']) if doc['ids'] else 'author.orcid:' + '|'.join(doc['orcids']))
                filt += ',from_publication_date:2016-01-01,to_publication_date:2026-12-31'
                try:
                    for _ in range(40):
                        response, _headers = client.get('works', dict(filter=filt, per_page=200, cursor=doc['cursor']), kind='reviewed-author-window')
                        records = (response or {}).get('results') or []
                        for record in records:
                            doc['records'][record['id']] = record
                        doc['cursor'] = ((response or {}).get('meta') or {}).get('next_cursor')
                        doc['status'] = 'complete' if not records or not doc['cursor'] else 'pending'
                        save_checkpoint(path, doc)
                        if doc['status'] == 'complete':
                            break
                    else:
                        doc['status'] = 'pagination_cap_requires_resume'
                except oa_api.OAError as exc:
                    doc.update(status='api_partial_requires_resume', error=oa_api.redact(str(exc)))
        if not path.exists() or doc['status'] != 'complete':
            save_checkpoint(path, doc)
        matcher = Name(p['names'])
        dropped = collections.Counter()
        rows = []
        for w in doc['records'].values():
            if not 2016 <= int(w.get('publication_year') or 0) <= 2026 or str(w.get('publication_date') or '') > TODAY:
                dropped['outside_window_or_future'] += 1
                continue
            if w.get('type') in NOT_PAPERS | {'editorial', 'conference-abstract', 'study-registration'}:
                dropped['non_paper_type:' + str(w.get('type'))] += 1
                continue
            authors = [a for a in w.get('authorships', []) if
                       (((a.get('author') or {}).get('id') in doc['ids']) if doc['ids'] else
                        str((a.get('author') or {}).get('orcid') or '').rsplit('/', 1)[-1] in doc['orcids'])
                       and matcher.match(a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
            restricted=set(p.get('scope_to_owned_bibliography',[]))
            owned=w['id'] in set(p.get('reviewed_source_work_ids',[])) or ndoi(w.get('doi')) in set(p.get('owned_dois',[])) or norm_title(w.get('title') or '') in set(p.get('owned_titles',[]))
            authors=[a for a in authors if (a.get('author') or {}).get('id') not in restricted or owned]
            if not authors:
                dropped['reviewed_id_but_incompatible_byline'] += 1
                continue
            venue = ((w.get('primary_location') or {}).get('source') or {}).get('display_name') or ''
            if venue.strip().lower() == 'the conversation':
                dropped['journalistic_commentary'] += 1
                continue
            why = not_a_paper(dict(title=w.get('title') or '', type=w.get('type'), doi=ndoi(w.get('doi')), venue=venue,
                                   byline=[a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '' for a in w.get('authorships', [])]))
            if why:
                dropped['non_paper:' + why] += 1
                continue
            if not (w.get('title') or '').strip():
                dropped['missing_title'] += 1
                continue
            affiliations = sorted({s for a in authors for s in a.get('raw_affiliation_strings', []) if s})
            doi = ndoi(w.get('doi'))
            locations = [w.get('primary_location') or {}, w.get('best_oa_location') or {}] + (w.get('locations') or [])
            rows.append(dict(pi=p['pi'], year=w['publication_year'], publication_date=w.get('publication_date'), title=w['title'],
                             doi=doi, openalex=w['id'], paper_url='https://doi.org/' + doi if doi else next((l['landing_page_url'] for l in locations if l.get('landing_page_url')), w['id']),
                             pdf_urls=json.dumps(sorted({l['pdf_url'] for l in locations if l.get('pdf_url')})), venue=venue, type=w.get('type'),
                             author_ids=json.dumps(sorted({(a.get('author') or {}).get('id') for a in authors if (a.get('author') or {}).get('id')})),
                             raw_affiliations=json.dumps(affiliations, ensure_ascii=False), source_sha256=work_sha(w),
                             scope='Faculty bibliography across all affiliations; USC lab admission is separately evidenced'))
        all_rows.extend(rows)
        receipt = dict(pi=p['pi'], status=doc['status'], fetched_records=len(doc['records']), retained_papers=len(rows),
                       query_author_ids=doc['ids'], query_orcids=doc['orcids'] if not doc['ids'] else [], dropped=dict(dropped))
        receipts.append(receipt)
        print(json.dumps(receipt, ensure_ascii=False), flush=True)
        (OUT / 'takeover-bibliography-progress.json').write_text(json.dumps(dict(receipts=receipts, calls=client.requests, credits=client.used, remaining=client.remaining), indent=2, ensure_ascii=False) + '\n')
        if doc['status'] == 'api_partial_requires_resume':
            break
    all_rows.sort(key=lambda r: (r['pi'], -r['year'], r['title']))
    if all_rows:
        with (OUT / 'faculty-bibliography-2016-2026.csv').open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(all_rows[0]))
            writer.writeheader()
            writer.writerows(all_rows)
    summary = dict(faculty_targeted=len(pis), faculty_receipts=len(receipts), author_queries_exhausted=sum(r['status'] == 'complete' for r in receipts),
                   faculty_paper_links=len(all_rows), distinct_openalex_works=len({r['openalex'] for r in all_rows}),
                   calls_this_run=client.requests, credits_this_run=client.used, remaining_credits=client.remaining, receipts=receipts,
                   completeness='Exhausted recorded reviewed-author API queries where status is complete; not a guarantee that the index contains every paper.')
    (OUT / 'takeover-bibliography-result.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n')
    with gzip.open(OUT / 'author-query-records.jsonl.gz', 'wt') as retained:
        for checkpoint in sorted(checkpoints.glob('*.json.gz')):
            doc=json.load(gzip.open(checkpoint,'rt'))
            for record in doc['records'].values():
                retained.write(json.dumps(dict(pi=doc['pi'],record=record),ensure_ascii=False)+'\n')
    print('Faculty bibliography', len(all_rows), 'links;', summary['author_queries_exhausted'], '/', len(pis), 'author queries exhausted', flush=True)


if __name__ == '__main__':
    main()
