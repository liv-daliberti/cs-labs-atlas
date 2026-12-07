"""Publish all-year native results and the inspectable source inventory."""
import collections
import csv
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P

OUT=Path(os.environ['TAU_REPORT'])
RECIPE=Path(os.environ['TAU_TABLE_DIR'])


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):h.update(block)
    return h.hexdigest()


def main():
    result=json.loads((OUT/'integration-result.json').read_text())
    receipt=json.loads((OUT/'receipt.json').read_text())
    history=json.loads((OUT/'faculty-history-review.json').read_text())
    before={p['pi']:p for p in json.loads((OUT/'native-before-integration'/'pis.json').read_text())}
    after=json.loads(P.data('pis.json','tau').read_text())
    with (OUT/'papers-flagged.csv').open() as f:flags=list(csv.DictReader(f))
    by_pi=collections.defaultdict(collections.Counter)
    for r in flags:by_pi[r['pi']][r['integration_status']]+=1
    summaries=[dict(pi=p['pi'],native_before=before[p['pi']]['counts']['labPapers'],native_after=p['counts']['labPapers'],
                    admitted_discovery_records=by_pi[p['pi']]['admitted_native'],flagged_discovery_records=by_pi[p['pi']]['flagged_not_admitted'])
               for p in sorted(after,key=lambda p:p['pi'])]
    for name,data in [('integration-lab-summary.csv',summaries),('labs-without-admitted-papers.csv',[r for r in summaries if not r['native_after']])]:
        with (OUT/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(summaries[0]));w.writeheader();w.writerows(data)
    yearly=list(csv.DictReader((OUT/'papers-by-year.csv').open()))
    distinct=list(csv.DictReader((OUT/'papers-distinct.csv').open()))
    receipt['native_only_inventory_associations']=sum(r['source']=='Native rebuild from frozen source and reviewed evidence' for r in flags)
    (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    years='\n'.join(f"| {r['year']} | {int(r['source_associations']):,} | {int(r['native_pi_paper_links']):,} | {int(r['distinct_native_works']):,} | {r['labs_with_papers']} |" for r in yearly)
    total=sum(result['discovery_flags'].values());held=result['discovery_flags'].get('flagged_not_admitted',0)
    text=f'''# Tel Aviv publication recovery — 2016–2026

The rebuilt native package contains **{result['pi_paper_links_after']:,} PI–paper links across {result['labs_with_papers_after']} of 108 labs**, up from {result['pi_paper_links_before']} links across {result['labs_with_papers_before']} labs. The distinct-paper export contains {len(distinct):,} bibliographic records after grouping DOI or native identifiers ({result['unique_native_works']:,} distinct native work IDs before DOI grouping). All {result['original_links_preserved']} original links, all faculty and all student records were preserved. Every requested year, 2016 through 2026 inclusive, is represented.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

## Coverage by year

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with admitted papers |
| --- | ---: | ---: | ---: | ---: |
{years}

## What was searched and admitted

The search covered all 108 existing PIs and all years 2016–2026, using the retained Tel Aviv OpenAlex snapshot, original profiles and publications from the official DBLP bulk dump, and OpenAlex author queries across the entire window. The full-window query made {receipt['full_window_api']['calls']} calls and found {receipt['full_window_api']['novel_source_associations']:,} additional source associations. Original API responses and their hashes are retained. These associations include duplicate bibliographies and paper versions, so they are not all additional distinct papers. The frozen institution sweep was preserved; source responses created after its cutoff were reviewed separately under D-0073.

The first isolated trial recovered 495 links and was almost entirely 2026. This final rebuild adds verified historical evidence: **{len(history['periods'])} faculty appointment histories**, **{len(history['dated_roster_proofs'])} dated roster entries**, and **{len(history.get('dated_person_proofs',[]))} dated personal-page, faculty-navigation or author-biography proofs**. Exact original source bytes were hash-verified before applying each decision. Appointment dates come from explicit original biographies or CV chronologies; dated faculty quotes prove individual years. Dated roster and personal-page quotes prove their recorded calendar years; unproved gaps remain flagged. No appointment dates are inferred solely from publication years. Tel Aviv’s existing listing-continuity setting is preserved.

Author identities were reviewed against names, publication fields, raw authorships, source-owned homepages, original DBLP XML, school coauthors and ORCID compatibility. The initial identity review supports 107 OpenAlex and 85 DBLP bindings; the native identity pass can add independently supported bindings. Eleven incompatible Cohen candidate IDs remain rejected. A conflicting Gil Cohen cluster remains marked for per-work evidence. Primary sources support the publication aliases Sharon Shoham and Rafael Pass. Eight original faculty quotes were also repaired from their retained, hash-verified named headings.

All additions pass the regular native identity, authorship, appointment, paper-type and edition checks. Software, invited-talk-only records and the policy-report lead are held for the appropriate type or scholarly-paper review. Closed appointments retain the source's date precision, including Tamir Bendory's 2026 move. There are no changes to the set of accepted faculty or student records.

## Reading the complete inspected set

All **{total:,} inventory associations** have a final native status: {result['discovery_flags'].get('admitted_native',0):,} match admitted native records and {held:,} remain flagged. Every native association is represented in the inventory, including initial-only or reversed bylines absent from the original strict-name search. `papers-admitted.csv` is the exact native link set; `papers-distinct.csv` groups DOI or native IDs and lists the associated PIs. Source associations can outnumber admitted links because bibliographic versions are retained.

`papers-flagged.csv` identifies namesake or mixed author clusters, unbound identities, unproved institutional authorship, missing appointment proof, possible alternate versions and other native filters. A flag is a review lead, not an exact transcript of every builder rejection. These are the complete inspected results from the recorded sources, not a claim that every paper ever published by each lab has been found. Missing or inaccessible evidence and unresolved affiliations remain visible for follow-up. Other schools' recorded table observations were preserved.

## Receipts and reproduction

`receipt.json` pins original input hashes and source counts. `review-decisions.json` and `identity-integration-review.json` record author decisions. `faculty-history-review.json`, `history-decisions.json` and `person-history-decisions.json` retain approved date evidence; `named-year-source-review.json` records the original eight quote repairs. `all-years-api-review.csv` records each full-window source review, while `all-years-api-source-works.jsonl.gz` retains the original work responses. `late-review.json` retains the initial current-year review.

`trial-preservation-2026-only.json` records the initial limited trial; `trial-preservation.json`, `integration-result.json`, `native-validation.json` and `integration-manifest.json` record the full-window rebuild, preservation checks and final file hashes. The collection and integration scripts alongside this report use the repository's source-access policies, native path routing, isolated trial roots and commit-pinned Slurm jobs.
'''
    (OUT/'README.md').write_text(text)
    names=['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']
    paths={n:P.data(n,'tau') for n in names}
    reports=['papers-flagged.csv','papers-admitted.csv','papers-distinct.csv','papers-by-year.csv','integration-result.json','integration-lab-summary.csv','labs-without-admitted-papers.csv','native-validation.json','receipt.json','papers.csv','source-paper-records.csv','lab-summary.csv','dblp-persons.json.gz','openalex-source-works.jsonl.gz','identity-proposals.json','review-decisions.json','named-year-source-review.json','late-proposals.json','late-review.json','late-source-works.jsonl.gz','identity-integration-review.json','trial-preservation.json','trial-preservation-2026-only.json','faculty-history-review.json','history-decisions.json','person-history-decisions.json','all-years-api-proposals.json.gz','all-years-api-review.csv','all-years-api-source-works.jsonl.gz','historical-primary-sources.jsonl.gz','person-history-proposals.json.gz','roster-history-proposals.json.gz','historical-review-holds.json']
    paths.update({n:OUT/n for n in reports})
    paths.update({'table/'+n:RECIPE/n for n in ['table.md','table.csv','table.txt','snapshot.json','snapshot-ranked.json','onboarding-snapshot.json']})
    manifest={n:dict(path=str(p),sha256=digest(p),bytes=p.stat().st_size) for n,p in paths.items()}
    (OUT/'integration-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
