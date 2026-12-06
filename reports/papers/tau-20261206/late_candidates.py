"""Bounded, budgeted D-0073 search for labs lacking strict-name 2026 candidates."""
import csv
import gzip
import json
from pathlib import Path

import atlas_paths as P
import oa_api
import school_config as S
from cs_related_candidates import school_test
from pihier.common import WINDOW_START, work_sha
from post_snapshot_works import hits, query

OUT = Path(__file__).resolve().parent


def main():
    rows = list(csv.DictReader((OUT/'papers.csv').open()))
    covered = {r['pi'] for r in rows if r['year'] == '2026' and r['affiliation_status'] == 'tau_authorship'}
    proposals = json.loads((OUT/'identity-proposals.json').read_text())
    decisions = json.loads((OUT/'review-decisions.json').read_text())
    accepted = {n:v['openalex'] for n,v in proposals['auto'].items() if n not in decisions['held'] and n not in decisions['mixed']}
    accepted.update(decisions['accepted'])
    cl = oa_api.Client(cap=40, kind='tau-uncovered-current-year', floor=3000)
    output, receipt = [], []
    at_school = school_test('tau')
    with gzip.open(OUT/'late-source-works.jsonl.gz', 'wt') as evidence:
        for p in json.loads(P.data('pis.json','tau').read_text()):
            years = sorted({l['year'] for l in p.get('listings',[])})
            if p['pi'] in covered or 2026 not in years:
                continue
            ids = sorted(set(accepted.get(p['pi'],[]) + p.get('reviewedOpenAlex',[])))
            if not ids:
                receipt.append(dict(pi=p['pi'],status='no_reviewed_openalex_target'))
                continue
            try:
                fetched = query(cl, dict(ids=ids, orcids=[], pi=p['pi'], years=years))
            except oa_api.OAError as exc:
                receipt.append(dict(pi=p['pi'],status='api_unavailable',error=oa_api.redact(str(exc))))
                break
            retained = 0
            for w in fetched:
                evidence.write(json.dumps(dict(pi=p['pi'],record=w),ensure_ascii=False)+'\n')
                h = hits(w,set(ids),set(p.get('orcid',[])),at_school,years,int(str(WINDOW_START)[:4]),S.aff_rx('tau'))
                if not h:
                    continue
                output.append(dict(pi=p['pi'],work=w['id'],doi=w.get('doi'),title=w.get('title'),
                                   publication_date=w.get('publication_date'),created_date=w.get('created_date'),
                                   url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),
                                   sha256=work_sha(w),authorships=h,record=w))
                retained += 1
            receipt.append(dict(pi=p['pi'],status='checked',fetched=len(fetched),proposals=retained))
            print(receipt[-1],flush=True)
    (OUT/'late-proposals.json').write_text(json.dumps(dict(calls=cl.requests,credits=cl.used,remaining=cl.remaining,receipts=receipt,proposals=output),ensure_ascii=False,indent=1)+'\n')
    print('Late publication proposals',len(output),'calls',cl.requests,flush=True)


if __name__=='__main__':
    main()
