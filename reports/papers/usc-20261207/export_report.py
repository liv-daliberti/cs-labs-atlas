"""Export linked USC papers, broader career bibliographies, explicit holds and provenance."""
import collections
import csv
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path
import atlas_paths as P
from pihier.common import ndoi,norm_title
OUT=Path(os.environ['USC_REPORT'])
def read(p):return json.loads(Path(p).read_text())
def papers(p):return [json.loads(l)for l in gzip.open(p,'rt')if l.strip()]
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(name,rows,fields=None):
    with(OUT/name).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
def paper_url(r):
    if r.get('doi'):return'https://doi.org/'+ndoi(r['doi'])
    for k in ['landing','oa','openalex','dblp']:
        if isinstance(r.get(k),str)and r[k].startswith(('http://','https://')):return r[k]
    return'https://dblp.org/rec/'+r['work']if r.get('work')else''
def main():
    native=papers(P.data('lab_papers.jsonl.gz','usc'));pis=read(P.data('pis.json','usc'));mapping=read(OUT/'faculty-entry-map.json')['canonical_for'];old=read(OUT/'native-before/pis.json');before=papers(OUT/'native-before/lab_papers.jsonl.gz');assert len(pis)==179 and len(old)==183
    assert {p['pi']for p in pis}==set(mapping.values());assert{i for p in pis for i in p['personIds']}==({i for p in old for i in p['personIds']}|set(read(OUT/'faculty-entry-map.json').get('additional_existing_collection_ids_preserved',[])))
    indices={}
    for r in native:
        for e in[r]+r.get('editions',[]):
            for k in ['oa','work','doi']:
                if e.get(k):indices[(r['pi'],ndoi(e[k])if k=='doi'else e[k])]=r
    assert all((mapping[r['pi']],r.get('oa')or r.get('work'))in indices for r in before)
    shutil.copy2(P.data('lab_papers.jsonl.gz','usc'),OUT/'native-papers-originals.jsonl.gz')
    admitted=[dict(pi=r['pi'],year=r['year'],publication_date=r.get('date')or'',title=r['title'],doi=ndoi(r.get('doi')),openalex=r.get('oa')or'',work=r.get('work')or'',paper_url=paper_url(r),identity=r.get('identity')or'',appointment=json.dumps(r.get('appointment'),ensure_ascii=False))for r in sorted(native,key=lambda r:(r['pi'],-r['year'],r['title']))];assert all(r['paper_url'].startswith(('http://','https://'))for r in admitted);write('papers-admitted.csv',admitted)
    distinct={}
    for r in admitted:
        key=r['openalex']or r['work']
        if key not in distinct:distinct[key]={k:v for k,v in r.items()if k not in ['pi','identity','appointment']};distinct[key]['faculty']=[]
        distinct[key]['faculty'].append(r['pi'])
    for r in distinct.values():r['faculty']='; '.join(sorted(set(r['faculty'])))
    write('papers-distinct.csv',list(distinct.values()));write('papers-by-year.csv',[dict(year=y,faculty_paper_links=sum(r['year']==y for r in native),distinct_native_works=len({r.get('oa')or r.get('work')for r in native if r['year']==y}),faculty_with_papers=len({r['pi']for r in native if r['year']==y}))for y in range(2016,2027)])
    bib=list(csv.DictReader((OUT/'faculty-bibliography-combined-2016-2026.csv').open()));bkeys={(r['pi'],r['doi']or r['openalex']or r['dblp'])for r in bib};btitles={(r['pi'],norm_title(r['title']),int(r['year']))for r in bib};added=0
    for r in native:
        key=(r['pi'],ndoi(r.get('doi'))or r.get('oa')or r.get('work'));tk=(r['pi'],norm_title(r['title']),r['year'])
        if key in bkeys or tk in btitles:continue
        row={k:''for k in bib[0]};row.update(pi=r['pi'],year=str(r['year']),publication_date=r.get('date')or'',title=r['title'],doi=ndoi(r.get('doi')),openalex=r.get('oa')or'',paper_url=paper_url(r),pdf_urls='[]',venue=r.get('venue')or'',type=r.get('type')or'',author_ids='[]',raw_affiliations=json.dumps((r.get('authorship')or{}).get('raw_affiliations')or[]),source_sha256=digest(P.data('lab_papers.jsonl.gz','usc')),scope='All-affiliation bibliography; independently admitted native USC frozen/reviewed source.',dblp='https://dblp.org/rec/'+r['work']if r.get('work')and not r['work'].startswith('http')else'',source_kind='Native USC frozen/reviewed source; absent or merged in live author index',source_entries=json.dumps([r['pi']]),source_openalex_ids=json.dumps([r['oa']]if r.get('oa')else[]),source_record_sha256s='[]');bib.append(row);bkeys.add(key);btitles.add(tk);added+=1
    bib.sort(key=lambda r:(r['pi'],-int(r['year']),r['title']));assert all(2016<=int(r['year'])<=2026 and r['paper_url'].startswith(('http://','https://'))for r in bib);write('faculty-bibliography-combined-2016-2026.csv',bib)
    bc=collections.Counter(r['pi']for r in bib);nc=collections.Counter(r['pi']for r in native);bindings=read(P.data('identity-bindings-school.json','usc'));status=[]
    for r in bib:
        ids=[r['doi'],r['openalex'],*r['dblp'].split('; '),*json.loads(r['source_openalex_ids']or'[]')];hit=next((indices[(r['pi'],k)]for k in ids if k and(r['pi'],k)in indices),None);status.append(dict(r,native_status='admitted_or_retained_edition'if hit else'outside_or_unverified_USC_lab_scope',native_work=(hit.get('oa')or hit.get('work'))if hit else''))
    write('faculty-bibliography-status.csv',status)
    summary=[dict(pi=p['pi'],source_entries='; '.join(n for n,c in mapping.items()if c==p['pi']),person_ids='; '.join(p['personIds']),departments='; '.join(p['departments']),native_USC_links=nc[p['pi']],faculty_bibliography_entries=bc[p['pi']],verified_query_author_ids='; '.join(bindings[p['pi']]['openalex']),native_links_by_year=json.dumps({str(y):sum(r['pi']==p['pi']and r['year']==y for r in native)for y in range(2016,2027)}),status='has_verified_USC_papers'if nc[p['pi']]else'no_native_USC_admission',funnel=json.dumps(p.get('funnel'),ensure_ascii=False))for p in sorted(pis,key=lambda p:p['pi'])];write('faculty-summary.csv',summary)
    queries=read(OUT/'takeover-bibliography-result.json');combined=read(OUT/'takeover-combined-bibliography-result.json');combined.update(combined_faculty_bibliography_records=len(bib),native_package_additions=combined.get('native_package_additions',0)+added,faculty_with_records=len(bc),records_by_faculty=dict(sorted(bc.items())),records_by_year={str(y):sum(int(r['year'])==y for r in bib)for y in range(2016,2027)});(OUT/'takeover-combined-bibliography-result.json').write_text(json.dumps(combined,indent=2,ensure_ascii=False)+'\n')
    result=dict(school='usc',original_faculty_source_entries=183,faculty=179,faculty_with_bibliography=len(bc),author_queries_exhausted=queries['author_queries_exhausted'],faculty_bibliography_entries=len(bib),native_USC_links_before=len(before),native_USC_links=len(native),labs_with_native_USC_papers=sum(bool(nc[p['pi']])for p in pis),remaining_empty_native_labs=[p['pi']for p in pis if not nc[p['pi']]],unique_native_work_ids=len(distinct),native_links_by_year={str(y):sum(r['year']==y for r in native)for y in range(2016,2027)},all_original_faculty_ids_and_paper_links_preserved=True,native_sha256=digest(P.data('lab_papers.jsonl.gz','usc')),package_path=str(P.data('lab_papers.jsonl.gz','usc')),source_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),scope='Career bibliography2016–2026 across all affiliations; native USC lab papers separately satisfy identity, affiliation, faculty-date, genre and edition rules.',completeness='All183 recorded source-label author queries exhausted. Retained mixed-cluster candidates and unresolved native associations remain explicitly separate; indexes and owned lists cannot guarantee every real-world paper.')
    if os.environ.get('USC_CANONICAL')=='1':
        trial=Path(os.environ['USC_TRIAL_ROOT']);env=dict(os.environ,CS_ATLAS_CODE=str(trial),CS_ATLAS_HIERARCHY=str(trial/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(trial/'school-data'),CS_ATLAS_LISTINGS=str(trial/'listings'))
        import subprocess
        old_path=Path(subprocess.check_output([str(P.PY),'-c',"import atlas_paths as P;print(P.data('lab_papers.jsonl.gz','usc'))"],env=env,text=True).strip());assert papers(old_path)==native;assert digest(old_path)==result['native_sha256'];result['canonical_matches_trial']=True
    (OUT/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    (OUT/'README.md').write_text(f'''# USC faculty papers, 2016–2026

- **{len(native):,} native USC faculty-paper links** across {result['labs_with_native_USC_papers']}/179 faculty, from 71 links across 6 before this pass.
- **{len(bib):,} linked career bibliography entries** across {len(bc)}/179 faculty; all 183 original source-label author queries exhausted.
- Four source-proven duplicate label pairs are consolidated. All 183 source entries and original person IDs remain accounted for in `faculty-entry-map.json`.

`papers-admitted.csv` contains the native USC paper links. `papers-distinct.csv` groups their native work identifiers. `faculty-bibliography-combined-2016-2026.csv` includes papers from every affiliation. `faculty-bibliography-status.csv` identifies which entries have native admission or retained editions; absence from the native package does not reject career authorship. `faculty-summary.csv` lists each faculty member and annual native counts.

Mixed author/profile records were restricted using proper disambiguated bibliographies and independently owned publication lists. Shri Narayanan’s electrochemistry namesake and Lan Luo’s mixed unassigned DBLP profile are excluded as identity anchors. Source responses and review decisions remain available for audit. Xiaohui Chen’s separately retained own publication page contributes 47 explicit linked citations in the requested window; the combined CSV retains their paper links and source provenance independently of mixed provider records. Stephen Lu’s proper API cluster is restricted to individually inspected originals; five older ASEE entries with uncertain or contradicted provider dates remain held. Appointment observations from older CVs are bounded by their document dates unless separate current faculty evidence corroborates continuing service.

`manifest.json` records output and input hashes and verifies the raw bytes of retained primary originals. `primary-record-source-holds.json` records sources that could not be fetched under their robots policies. The three missing superseded generic navigation captures in `primary-source-index.json` supply no admitted faculty or paper evidence.

`papers.csv` and `source-paper-records.csv` are initial candidate inventories. Use `papers-admitted.csv` for verified native admissions and the combined bibliography for reviewed authorship across all affiliations. Paper URLs are populated, but individual link availability has not been exhaustively tested. Full-text and code collection were outside this pass.

Remaining native zeros: {', '.join(result['remaining_empty_native_labs'])or'none'}. Mark William Redekopp’s two apparent recent provider entries are publisher-dated 2009 and 2013; they are excluded from this 2016–2026 bibliography. Query exhaustion does not guarantee that the indexes contain every real-world publication. Independent accuracy gates are not self-certified by this collection.
''')
    print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
