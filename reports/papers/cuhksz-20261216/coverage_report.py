"""Measure every native The Chinese University of Hong Kong, Shenzhen PI; zero eligible papers never means no papers exist."""
import collections
import gzip
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import atlas_paths as P
import stage_gate


def main():
    out = Path(os.environ['CUHKSZ_RUN_DIR'])
    pis = json.loads(P.data('pis.json', 'cuhksz').read_text())
    report = json.loads(P.data('report.json', 'cuhksz').read_text())
    persons = json.loads(gzip.decompress(P.data('dblp-dump-persons-school.json.gz', 'cuhksz').read_bytes()))['persons']
    with gzip.open(P.data('lab_papers.jsonl.gz', 'cuhksz'), 'rt') as stream:
        papers = [json.loads(line) for line in stream]
    native_names = {p['pi'] for p in pis}
    expected_names = {p['name'] for p in stage_gate.pis_of('cuhksz')}
    assert native_names == expected_names, dict(missing=sorted(expected_names-native_names), extra=sorted(native_names-expected_names))
    assert len(native_names) == len(pis)
    assert set(p['pi'] for p in papers) <= native_names
    counts = collections.Counter(p['pi'] for p in papers)
    receipt = P.data('report.json', 'cuhksz').parent / '.incremental-build.json'
    saved = json.loads(receipt.read_text())
    for name, digest in saved['outputs'].items():
        if digest:
            assert hashlib.sha256((receipt.parent / name).read_bytes()).hexdigest() == digest
    original = json.loads((out / 'initial-native-pis.json').read_text())
    issued_ids = {i for p in original for i in p.get('personIds') or []}
    rebuilt_ids = {i for p in pis for i in p.get('personIds') or []}
    roster = dict(original_professors=len(original), native_groups=len(pis),
                  missing_issued_person_ids=sorted(issued_ids - rebuilt_ids),
                  count_matches_original=len(original) == len(pis))
    roster['expected_current_groups'] = len(expected_names)
    roster['ready_for_review'] = len(pis) == len(expected_names) and not roster['missing_issued_person_ids']
    rows = []
    for pi in sorted(pis, key=lambda p: p['pi']):
        bibliography = {q['key']: q for pid in pi.get('dblp') or []
                        for q in persons.get(pid, {}).get('pubs') or []
                        if 2016 <= int(q.get('year') or 0) <= 2026}
        n = counts[pi['pi']]
        assert n == pi['counts']['labPapers']
        row = dict(professor=pi['pi'], person_ids=pi.get('personIds'), names=pi['names'],
                   eligible_papers=n, status='eligible_papers_found' if n else 'unresolved_no_eligible_papers_yet',
                   dblp=pi.get('dblp') or [], reviewed_openalex=pi.get('reviewedOpenAlex') or [],
                   anchored_openalex=pi.get('oaAuthorIds') or [], orcid=pi.get('orcid') or [],
                   dblp_window_records=len(bibliography), search_funnel=pi.get('funnel') or {},
                   faculty_listing_years=sorted({x['year'] for x in pi.get('listings') or []}),
                   appointment_periods=pi.get('periods') or [])
        if not n:
            if not row['faculty_listing_years'] and not row['appointment_periods']:
                row['remaining'] = 'Reviewed appointment dates are missing. Do not substitute old employment dates or a current role observation for an interval.'
            elif not (row['dblp'] or row['reviewed_openalex'] or row['anchored_openalex'] or row['orcid']):
                row['remaining'] = 'Bibliographic identity unresolved; continue own-page and per-paper identity search.'
            else:
                row['remaining'] = 'No currently admitted The Chinese University of Hong Kong, Shenzhen paper. Inspect the identity, affiliation and appointment search funnel; this is not a claim of publication absence.'
        rows.append(row)
    recovery = P.data('dblp-recover.sqlite', 'cuhksz')
    recovery_counts = []
    if recovery.exists():
        with sqlite3.connect(f'file:{recovery}?mode=ro', uri=True) as db:
            recovery_counts = [dict(step=a, status=b, records=c) for a, b, c in db.execute(
                'select step,status,count(*) from tries group by step,status order by step,status')]
    summary = dict(school='cuhksz', measured_at=datetime.now(timezone.utc).isoformat(),
                   window=[2016, 2026], roster_reconciliation=roster, professors=len(rows), professors_with_eligible_papers=sum(bool(r['eligible_papers']) for r in rows),
                   professor_paper_relations=len(papers), unique_papers=len({p.get('work') or p.get('oa') for p in papers}),
                   unresolved_professors=[r['professor'] for r in rows if not r['eligible_papers']],
                   all_professors_accounted_for=True, universal_publication_completeness_claim=False,
                   package_built_at=report['builtAt'], provenance=report['provenance'],
                   recovery=recovery_counts, professors_detail=rows)
    (out / 'coverage.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    lines = ['# The Chinese University of Hong Kong, Shenzhen paper coverage, 2016–2026', '',
             f"Every one of the {len(rows)} current native PI groups is accounted for. "
             f"{summary['professors_with_eligible_papers']} have eligible The Chinese University of Hong Kong, Shenzhen papers; "
             f"the package contains {summary['unique_papers']:,} unique papers and {len(papers):,} professor–paper relations.", '',
             f"Roster reconciliation: {len(original)} original faculty records; {len(expected_names)} currently expected groups; {len(roster['missing_issued_person_ids'])} previously issued IDs missing; ready for review: {roster['ready_for_review']}.", '',
             'These are evidence-supported records, not a guarantee that every publication has been found. '
             'A zero below means no eligible paper is currently admitted, not that the professor published nothing.', '',
             '| Professor | Eligible The Chinese University of Hong Kong, Shenzhen papers | DBLP window records | Search status |',
             '| --- | ---: | ---: | --- |']
    for r in rows:
        lines.append(f"| {r['professor']} | {r['eligible_papers']} | {r['dblp_window_records']} | "
                     + ('found' if r['eligible_papers'] else r['remaining']) + ' |')
    (out / 'COVERAGE.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({k: summary[k] for k in ('professors','professors_with_eligible_papers','professor_paper_relations','unique_papers','unresolved_professors')}))


if __name__ == '__main__':
    main()
