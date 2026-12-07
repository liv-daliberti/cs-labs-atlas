"""Export complete inspected Rutgers results and reproducible final hashes."""
import collections,csv,hashlib,json,os
from pathlib import Path
import atlas_paths as P
OUT=Path(os.environ['RUTGERS_REPORT']);RECIPE=Path(os.environ['RUTGERS_TABLE_DIR'])
def rows(name):return list(csv.DictReader((OUT/name).open()))
def main():
    result=json.loads((OUT/'integration-result.json').read_text());receipt=json.loads((OUT/'receipt.json').read_text())
    old={p['pi']:p for p in json.loads((OUT/'native-before-integration'/'pis.json').read_text())};ps=json.loads(P.data('pis.json','rutgers').read_text())
    by_pi=collections.defaultdict(collections.Counter)
    for r in rows('papers-flagged.csv'):by_pi[r['pi']][r['integration_status']]+=1
    labs=[dict(pi=p['pi'],native_before=old[p['pi']]['counts']['labPapers'],native_after=p['counts']['labPapers'],
        admitted_discovery_records=by_pi[p['pi']]['admitted_native'],flagged_discovery_records=by_pi[p['pi']]['flagged_not_admitted']) for p in sorted(ps,key=lambda p:p['pi'])]
    for name,data in [('integration-lab-summary.csv',labs),('labs-without-admitted-papers.csv',[r for r in labs if not r['native_after']])]:
        with (OUT/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(labs[0]));w.writeheader();w.writerows(data)
    years='\n'.join(f"| {r['year']} | {int(r['source_associations']):,} | {int(r['native_pi_paper_links']):,} | {int(r['distinct_native_works']):,} | {r['labs_with_papers']} |" for r in rows('papers-by-year.csv'))
    distinct=len(rows('papers-distinct.csv'));total=sum(result['discovery_flags'].values());held=result['discovery_flags'].get('flagged_not_admitted',0)
    api=receipt.get('full_window_api',{})
    bibliography=json.loads((OUT/'takeover-combined-bibliography-result.json').read_text()) if (OUT/'takeover-combined-bibliography-result.json').exists() else None
    takeover=json.loads((OUT/'takeover-result.json').read_text()) if (OUT/'takeover-result.json').exists() else None
    empty_count=len(takeover['remaining_empty_labs']) if takeover else sum(not p['counts']['labPapers'] for p in ps)
    bibliography_text=(f"The full 2016–2026 faculty bibliography contains **{bibliography['combined_faculty_bibliography_records']:,} source-linked entries across all {bibliography['faculty']} listed faculty**: {bibliography['openalex_bibliography_records']:,} research records from exhausted reviewed-author queries plus {bibliography['dblp_only_additions']:,} additional official DBLP records. [Full faculty bibliography](faculty-bibliography-combined-2016-2026.csv) · [API query receipts](takeover-bibliography-result.json) · [Faculty gap queue](takeover-faculty-gaps.csv). This export includes work at every affiliation; editions can remain separate. Datasets, editorials, abstracts and journalistic commentary are excluded by the recorded quality filters. Every row has a paper URL.\n\n" if bibliography else '')
    takeover_text=(f"The owner-requested takeover recovered **{takeover['additional_links']:,} additional Rutgers PI–paper links** beyond the interrupted {takeover['previous_native_links']:,}-link trial. All previously admitted links, all 126 faculty and all student records were preserved. [Verified appointment repairs](takeover-period-review.json) cover 22 faculty; dated CVs and archived pages retain their actual observation bounds. [Exact takeover preservation result](takeover-result.json).\n\n" if takeover else '')
    text=f'''# Rutgers publication recovery — 2016–2026

The rebuilt package contains **{result['pi_paper_links_after']:,} PI–paper links across {result['labs_with_papers_after']} of {result['pi_count_after']} labs**, up from {result['pi_paper_links_before']:,} links across {result['labs_with_papers_before']} labs. The distinct-paper export groups {distinct:,} DOI/native bibliographic records ({result['unique_native_works']:,} native work IDs). All {result['pi_count_before']} accepted PI records, all {result['original_links_preserved']} original paper links and all student records were preserved.

[Updated table](../../schools/easy-wins-20261126/table.md) · [Every admitted PI–paper link](papers-admitted.csv) · [Distinct admitted papers and their PIs](papers-distinct.csv) · [Complete inspected inventory and flags](papers-flagged.csv) · [Counts by lab](integration-lab-summary.csv) · [Remaining empty labs](labs-without-admitted-papers.csv)

{bibliography_text}{takeover_text}The {empty_count} remaining zero-link labs are named in the gap export. Their bibliographic candidates remain visible; an empty admitted lab is not a finding that the person published no papers.

| Year | Source associations | Admitted PI–paper links | Native work IDs | Labs with papers |
| --- | ---: | ---: | ---: | ---: |
{years}

The search covers every existing PI and all years 2016–2026 inclusive using the retained institutional OpenAlex snapshot, original author profiles and complete publication lists in the official DBLP bulk dump, public owned homepages and full-window OpenAlex author queries. The latter made {api.get('calls',0)} calls and found {api.get('novel_source_associations',0):,} novel source associations; original responses are retained. This is the complete inspected set from the recorded sources, not a claim that every paper ever produced by these labs has been found.

Every one of the {total:,} inventory associations has a final status: {total-held:,} match native records and {held:,} remain flagged. Source versions and duplicate bibliographies can outnumber native links. The exact native set is in `papers-admitted.csv`; `papers-distinct.csv` groups DOI/native identifiers and lists each associated PI. Flags identify unbound or incompatible identities, absent institutional authorship, unproved appointment years, possible other versions, and remaining native filters. They are review leads, not exact transcripts of all builder rejection reasons.

Identity proposals are reviewed against retained full school bylines, official bulk-bibliography records and owned pages. Original responses and source evidence are retained. Unresolved identities remain flagged. Institutional attribution follows the charter's identifiers and byline rules; the accepted PI set is preserved.

The normal native identity, institutional authorship, appointment-date, paper-type and edition guards remain in force. Appointment evidence comes from existing dated university rosters and individually reviewed explicit faculty or independent PI appointment histories. Unproved appointment gaps are not bridged by publication dates. Current staff cards do not establish earlier faculty start dates. The frozen institution sweep is preserved; reviewed responses created after its cutoff are handled separately under D-0073.

The [archived catalogue review](catalogue-roster-review.json) maps 255 faculty entries in 109 retained catalogue pages. Those multi-year editions remain unaccepted date leads: their edition starts are not treated as observed faculty years. Individually dated primary biographies are reviewed separately.

Source-access refusals and failed transports are retained and respected. Unresolved records and inaccessible evidence remain visible for follow-up. Other schools' recorded scientific table observations are preserved.

`receipt.json` pins source inputs and counts. `identity-integration-review.json` and `review-decisions.json` document accepted identities and unresolved holds; `identity-primary-originals.json.gz` retains owned primary evidence. `faculty-history-review.json` and the retained original bytes document date evidence. `all-years-api-review.csv` records late-work decisions. `trial-preservation.json` and `native-validation.json` verify the rebuilt package. `integration-manifest.json` pins all published artifacts by SHA-256. Scripts alongside this report use routed data paths, isolated trial roots and commit-pinned Slurm jobs.
'''
    (OUT/'README.md').write_text(text)
    names=['pis.json','students.json','report.json','lab_papers.jsonl.gz','student_papers.jsonl.gz','identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json','paper-claim-review.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz']
    paths={n:P.data(n,'rutgers') for n in names if P.data(n,'rutgers').exists()}
    for name in ['papers-flagged.csv','papers-admitted.csv','papers-distinct.csv','papers-by-year.csv','integration-result.json','integration-lab-summary.csv','labs-without-admitted-papers.csv','native-validation.json','receipt.json','papers.csv','source-paper-records.csv','lab-summary.csv','dblp-persons.json.gz','openalex-source-works.jsonl.gz','identity-proposals.json','review-decisions.json','identity-integration-review.json','trial-preservation.json','faculty-history-review.json','all-years-api-proposals.json.gz','all-years-api-review.csv','all-years-api-source-works.jsonl.gz','historical-primary-sources.jsonl.gz','name-aliases.json','identity-primary-originals.json.gz','low-volume-author-decisions.json','new-orcid-targets.json','history-decisions.json','roster-history-review.json','unlisted-history-review.json','render-regression.json','baseline-files.json','native-baseline.jsonl.gz','integration-dblp-xml.json.gz']:
        if (OUT/name).exists():paths[name]=OUT/name
    for name in ['campus-review.json','owned-doi-identity-records.json.gz','source-freeze.json','catalogue-source-pages.json','catalogue-observation-proposals.json','catalogue-roster-review.json']:
        if (OUT/name).exists():paths[name]=OUT/name
    for name in ['README.md','faculty-bibliography-2016-2026.csv','faculty-bibliography-combined-2016-2026.csv','takeover-bibliography-result.json','takeover-combined-bibliography-result.json','takeover-api-collection-receipt.json','takeover-author-records.jsonl.gz','takeover-result.json','takeover-faculty-gaps.csv','takeover-paper-inventory.csv','takeover-papers-admitted.csv','takeover-period-decisions.json','takeover-period-review.json','takeover-period-originals.json.gz','takeover-primary-originals.json.gz','takeover-retained-website-sources.json.gz','takeover-late-paper-review.json']:
        if (OUT/name).exists():paths[name]=OUT/name
    paths.update({'table/'+n:RECIPE/n for n in ['table.md','table.csv','table.txt','snapshot.json','snapshot-ranked.json','onboarding-snapshot.json']})
    proof=RECIPE/'onboarding-copy-counts'/'rutgers'/'copies.json'
    if proof.exists():paths['table/copy-counts/rutgers']=proof
    manifest={n:dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size) for n,p in paths.items()}
    (OUT/'integration-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
