"""Export verified UCR links, complete faculty bibliography coverage and explicit gaps."""
import collections
import csv
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P
import school_config as S
from pihier.common import ndoi, norm_title
from pihier.periods import contains

OUT=Path(os.environ['UCR_REPORT'])


def read(path):
    return json.loads(Path(path).read_text())


def papers(path):
    return [json.loads(line)for line in gzip.open(path,'rt')if line.strip()]


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb')as f:
        for b in iter(lambda:f.read(4<<20),b''):h.update(b)
    return h.hexdigest()


def write(name,rows,fields=None):
    with (OUT/name).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)


def main():
    pis=read(P.data('pis.json','ucr'));native=papers(P.data('lab_papers.jsonl.gz','ucr'))
    shutil.copy2(P.data('lab_papers.jsonl.gz','ucr'),OUT/'native-papers-originals.jsonl.gz')
    old=read(OUT/'native-before/pis.json');before=papers(OUT/'native-before/lab_papers.jsonl.gz')
    assert len(pis)==len(old)==90 and {p['pi']for p in pis}=={p['pi']for p in old}
    assert read(P.data('students.json','ucr'))==read(OUT/'native-before/students.json')
    assert papers(P.data('student_papers.jsonl.gz','ucr'))==papers(OUT/'native-before/student_papers.jsonl.gz')
    old_keys={(r['pi'],r.get('oa')or r.get('work'))for r in before};indices={}
    for r in native:
        for e in [r]+r.get('editions',[]):
            for k in ['oa','work','doi']:
                if e.get(k):indices[(r['pi'],ndoi(e[k])if k=='doi'else e[k])]=r
    assert all(k in indices for k in old_keys)
    def url(r):
        return 'https://doi.org/'+ndoi(r['doi']) if r.get('doi') else next((r[k]for k in ['landing','oa','work','openalex','dblp']if isinstance(r.get(k),str)and r[k].startswith(('https://','http://'))),('https://dblp.org/rec/'+r['work'])if r.get('work')else'')
    admitted=[dict(pi=r['pi'],year=r['year'],publication_date=r.get('date'),title=r['title'],doi=r.get('doi')or'',openalex=r.get('oa')or'',work=r.get('work')or'',paper_url=url(r),identity=r.get('identity')or'',appointment=json.dumps(r.get('appointment'),ensure_ascii=False))for r in sorted(native,key=lambda r:(r['pi'],-r['year'],r['title']))]
    assert admitted and all(r['paper_url'].startswith(('http://','https://'))for r in admitted)
    write('papers-admitted.csv',admitted)
    distinct={}
    for row in admitted:
        key=row['doi']or row['openalex']or row['work']
        if key not in distinct:distinct[key]={k:v for k,v in row.items()if k not in ['pi','identity','appointment']};distinct[key]['faculty']=[]
        distinct[key]['faculty'].append(row['pi'])
    for row in distinct.values():row['faculty']='; '.join(sorted(set(row['faculty'])))
    write('papers-distinct.csv',list(distinct.values()))
    write('papers-by-year.csv',[dict(year=y,faculty_paper_links=sum(r['year']==y for r in native),distinct_native_works=len({r.get('oa')or r.get('work')for r in native if r['year']==y}),faculty_with_papers=len({r['pi']for r in native if r['year']==y}))for y in range(2016,2027)])
    write('primary-publication-leads.csv',[dict(pi='Sonali Chaturvedi',year=2026,title='A Streamlined Protocol for Modeling Human Cytomegalovirus Latency in Kasumi-3 Cells',source_url='https://www.chaturvedilab.org/pi',source_asset='https://www.chaturvedilab.org/static/js/main.bc7c9cee.js',status='Faculty-owned publication list; independent paper URL and index record not located; excluded from verified native and indexed bibliography counts')])
    bibliography=list(csv.DictReader((OUT/'faculty-bibliography-combined-2016-2026.csv').open()))
    # Include admitted frozen-source works that have disappeared or merged in the live author index.
    bibids=set();bibtitles=set()
    for r in bibliography:
        for k in ['openalex','doi','dblp']:
            if r.get(k):bibids.add((r['pi'],ndoi(r[k])if k=='doi'else r[k]))
        bibtitles.add((r['pi'],norm_title(r['title']),int(r['year'])))
    native_added=0
    for r in native:
        keys=[(r['pi'],ndoi(r[k])if k=='doi'else r[k])for k in ['oa','doi','work']if r.get(k)]
        titlekey=(r['pi'],norm_title(r['title']),r['year'])
        if any(k in bibids for k in keys)or titlekey in bibtitles:continue
        row={k:''for k in bibliography[0]}
        row.update(pi=r['pi'],year=str(r['year']),publication_date=r.get('date')or'',title=r['title'],doi=ndoi(r.get('doi')),openalex=r.get('oa')or'',paper_url=url(r),pdf_urls='[]',venue=r.get('venue')or'',type=r.get('type')or'',author_ids=json.dumps([(r.get('authorship')or{}).get('author_id')]),raw_affiliations=json.dumps((r.get('authorship')or{}).get('raw_affiliations')or[]),source_sha256=digest(P.data('lab_papers.jsonl.gz','ucr')),scope='Faculty bibliography across all affiliations; verified native UCR source recovered separately',dblp='https://dblp.org/rec/'+r['work']if r.get('work')and not r['work'].startswith('http')else r.get('work')or'',source_kind='Verified native UCR package from frozen and reviewed source inputs; live author index absent or merged')
        bibliography.append(row);bibids.update(keys);bibtitles.add(titlekey);native_added+=1
    bibliography.sort(key=lambda r:(r['pi'],-int(r['year']),r['title']))
    write('faculty-bibliography-combined-2016-2026.csv',bibliography)
    combined=read(OUT/'takeover-combined-bibliography-result.json')
    combined.update(combined_faculty_bibliography_records=len(bibliography),native_package_additions=combined.get('native_package_additions',0)+native_added,distinct_bibliographic_identifiers=len({r['doi']or r['openalex']or r['dblp']for r in bibliography}),records_by_year={str(y):sum(int(r['year'])==y for r in bibliography)for y in range(2016,2027)},records_by_faculty=dict(sorted(collections.Counter(r['pi']for r in bibliography).items())))
    (OUT/'takeover-combined-bibliography-result.json').write_text(json.dumps(combined,indent=2,ensure_ascii=False)+'\n')
    assert {r['pi']for r in bibliography}=={p['pi']for p in pis}
    assert all(2016<=int(r['year'])<=2026 and r['paper_url'].startswith(('http://','https://'))for r in bibliography)
    counts=collections.Counter(r['pi']for r in native);bibcounts=collections.Counter(r['pi']for r in bibliography)
    bindings=read(P.data('identity-bindings-school.json','ucr'));overrides=read(P.data('census-overrides-school.json','ucr'))
    flagged=[]
    for r in bibliography:
        match=next((indices[(r['pi'],key)]for key in [r['openalex'],ndoi(r['doi']),r['dblp']]if key and (r['pi'],key)in indices),None)
        flags=[]
        if not match:
            p=next(p for p in pis if p['pi']==r['pi']);ov=overrides.get(r['pi'],{})
            years={l['year']for l in p['listings']}|{int(str(x['observed'])[:4])for x in ov.get('year_proofs',[])}
            periods=ov.get('periods',[])+p.get('periods',[])
            date=r.get('publication_date')or r['year']
            if int(r['year'])not in years and not any(contains(q.get('start'),q.get('end'),date,asof=q.get('asof'))=='supported'for q in periods if q.get('start')):flags.append('faculty_date_not_proved_for_this_year_or_boundary')
            if not S.aff_rx('ucr').search(r.get('raw_affiliations')or''):flags.append('UCR_authorship_not_asserted_in_bibliography')
            if not flags:flags.append('existing_native_identity_genre_affiliation_or_edition_review_required')
        flagged.append(dict(r,native_status='admitted_or_retained_edition'if match else 'outside_or_unverified_UCR_lab_scope',diagnostic_flags='; '.join(flags),native_work=(match.get('oa')or match.get('work'))if match else''))
    write('faculty-bibliography-status.csv',flagged)
    summaries=[]
    for p in sorted(pis,key=lambda p:p['pi']):
        name=p['pi'];byyear={str(y):sum(r['pi']==name and r['year']==y for r in native)for y in range(2016,2027)}
        summaries.append(dict(pi=name,departments='; '.join(p['departments']),native_UCR_links=counts[name],faculty_bibliography_entries=bibcounts[name],verified_query_author_ids='; '.join(bindings[name]['openalex']),native_links_by_year=json.dumps(byyear),status='has_verified_UCR_papers'if counts[name]else 'bibliography_retained_but_no_native_UCR_admission',funnel=json.dumps(p.get('funnel'),ensure_ascii=False)))
    write('faculty-summary.csv',summaries)
    queries=read(OUT/'takeover-bibliography-result.json');combined=read(OUT/'takeover-combined-bibliography-result.json')
    result=dict(school='ucr',faculty=90,faculty_with_bibliography=90,author_queries_exhausted=queries['author_queries_exhausted'],faculty_bibliography_entries=len(bibliography),native_UCR_links_before=len(before),native_UCR_links=len(native),labs_with_native_UCR_papers=sum(bool(counts[p['pi']])for p in pis),remaining_empty_native_labs=[p['pi']for p in pis if not counts[p['pi']]],unique_native_work_ids=len({r.get('oa')or r.get('work')for r in native}),native_links_by_year={str(y):sum(r['year']==y for r in native)for y in range(2016,2027)},baseline_faculty_and_all_students_preserved=True,native_sha256=digest(P.data('lab_papers.jsonl.gz','ucr')),package_path=str(P.data('lab_papers.jsonl.gz','ucr')),source_commit=os.environ.get('CS_ATLAS_SNAPSHOT_COMMIT'),research_bibliography_scope='All affiliations; bibliographic editions may remain separate. UCR lab admission is independently evidenced.',completeness='Recorded author queries exhausted and bound DBLP bibliographies inspected; source coverage cannot guarantee every real-world publication.')
    if os.environ.get('UCR_CANONICAL')=='1':
        trial=Path(os.environ['UCR_PRIVATE_ROOT']);query='import atlas_paths as P;print(P.data("lab_papers.jsonl.gz","ucr"))'
        import subprocess
        env=dict(os.environ,CS_ATLAS_CODE=str(trial),CS_ATLAS_HIERARCHY=str(trial/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(trial/'school-data'),CS_ATLAS_LISTINGS=str(trial/'listings'))
        path=subprocess.check_output([str(P.PY),'-c',query],env=env,text=True).strip()
        assert papers(path)==native,'Canonical native rows must equal the final isolated trial'
        result['canonical_matches_trial']=True
    (OUT/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    text=f'''# UC Riverside faculty papers, 2016–2026

The existing90 listed faculty were preserved. The full reviewed-author search exhausted90/90queries and inspected their bound official DBLP bibliographies.

- **{len(bibliography):,} faculty bibliography entries**, across all affiliations, cover every faculty member and every requested year. Every entry has a paper URL: `faculty-bibliography-combined-2016-2026.csv`.
- **{len(native):,} verified UCR PI-paper links**, across {result['labs_with_native_UCR_papers']}/90 faculty: `papers-admitted.csv`. These satisfy the existing identity, school, faculty-date, research-genre and edition guards.
- `faculty-summary.csv` contains all90 faculty and annual native counts; `faculty-bibliography-status.csv` distinguishes admitted editions from entries outside or without verified UCR lab scope.
- Zero-admission faculty: {', '.join(result['remaining_empty_native_labs'])or'none'}. Their bibliographies remain available; zero native admission is not a claim of zero publications. `primary-publication-leads.csv` retains the faculty-owned 2026 virology protocol whose independent paper URL and index record were not located.

Sources include the49,128-work frozen institutional sweep, the official monthly DBLP bulk dump, complete2016–2026reviewed-author queries, all11registrar-linked annual catalogues, retained owned faculty biographies/CVs, and literal dated faculty-role evidence. Existing snapshot and scientific admission guards were preserved. The original90 faculty and all original student rows and links were preserved.

The broader bibliography includes papers from before joining or after leaving UCR. Editions may remain separate. Exhausting these sources is not a guarantee that every publication exists in the indexes. The school’s independent accuracy gates are not self-certified by this collection.
'''
    (OUT/'README.md').write_text(text.replace('existing90','existing 90').replace('exhausted90/90queries','exhausted 90/90 queries').replace('all90 faculty','all 90 faculty').replace('the49,128-work','the 49,128-work').replace('complete2016–2026reviewed-author','complete 2016–2026 reviewed-author').replace('all11registrar-linked','all 11 registrar-linked').replace('original90 faculty','original 90 faculty'))
    files=['trial-reviewed-inputs.json','native-papers-originals.jsonl.gz','canonical-validation.json','papers-distinct.csv','papers-by-year.csv','primary-publication-leads.csv','trial-preservation.json','trial-validation.json','trial-pi-works-replay.json','canonical-pi-works-replay.json','papers-admitted.csv','faculty-bibliography-combined-2016-2026.csv','faculty-bibliography-status.csv','faculty-summary.csv','result.json','README.md','api-reconciliation.json','identity-integration-review.json','faculty-date-review.json']
    files+=['author-query-records.jsonl.gz','pi-work-originals.jsonl.gz','takeover-bibliography-result.json','takeover-combined-bibliography-result.json','api-collection-receipt.json','final-date-review.json','final-date-originals.json.gz','reviewed-primary-originals.json.gz','owned-primary-originals.json.gz','owned-doi-identity-records.json.gz','supplement-owned-records.json.gz','sonali-primary-asset.json.gz','sonali-owned-publications.json','dblp-persons.json.gz','integration-dblp-xml.json.gz','openalex-source-works.jsonl.gz','catalogue-targets.json','query-targets.json','review-decisions.json']+[f'catalogue-{y}.json.gz'for y in range(2016,2027)]
    manifest={n:dict(sha256=digest(OUT/n),bytes=(OUT/n).stat().st_size)for n in files if (OUT/n).exists()}
    (OUT/'export-manifest.json').write_text(json.dumps(dict(files=manifest,as_of='2026-12-07',reviewed_inputs={name:dict(sha256=digest(P.data(name,'ucr')),bytes=P.data(name,'ucr').stat().st_size)for name in ['identity-bindings-school.json','census-overrides-school.json','post-snapshot-works.json']},api_summary=combined),indent=2)+'\n')
    print(json.dumps(result,indent=2,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
