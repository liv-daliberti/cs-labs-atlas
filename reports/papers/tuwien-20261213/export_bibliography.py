"""Export all retained labs, provisional native links and source bibliographies."""
import collections
import csv
import gzip
import json
import os
import re
import sqlite3
import zlib
from pathlib import Path
import atlas_paths as P
from oa_identity_candidates import name_match
from pi_hierarchy import ndoi,norm_title,toks
from pihier.papers import not_a_paper

out=Path(os.environ['TU_REPORT']);target=out/'linked-labs';target.mkdir(exist_ok=True)
qualified_pis=json.loads(P.data('pis.json','tuwien').read_text())
qualified_names={p['pi'] for p in qualified_pis}
pis=json.loads((out/'before-pis.json').read_text()) if os.environ.get('TU_EXPORT_ORIGINAL_FRAME') == '1' else qualified_pis
bindings=json.loads(P.data('identity-bindings-school.json','tuwien').read_text())
with gzip.open(P.data('lab_papers.jsonl.gz','tuwien'),'rt')as stream:native=[json.loads(line)for line in stream]
db=json.load(gzip.open(out/'dblp-persons.json.gz','rt'))['persons']
rows={};native_count=collections.Counter(r['pi']for r in native)
def add(name,row,basis,native=False):
    if not row.get('title')or not 2016<=int(row.get('year')or 0)<=2026:return
    doi=ndoi(row.get('doi'));key=(name,doi,norm_title(row['title']),int(row['year']))
    url=row.get('paper_url')or('https://doi.org/'+doi if doi else row.get('landing')or row.get('oa')or row.get('dblp'))
    if not url:return
    record=rows.setdefault(key,dict(pi=name,year=int(row['year']),title=row['title'],doi=doi,paper_url=url,source_basis=[],native=False))
    record['native']|=native
    if basis not in record['source_basis']:record['source_basis'].append(basis)
    if native:record['paper_url']=url
# Retain every previously exported source candidate when the scientific PI
# cohort changes. Its current native flag is recomputed below, never inherited.
previous=out/'faculty-bibliography.csv'
if previous.exists():
    with previous.open() as stream:
        for row in csv.DictReader(stream):
            for basis in row['source_basis'].split('; '):
                add(row['pi'],row,'earlier_provisional_school_assignment' if basis == 'native_school_lab_assignment' else basis)
for row in native:add(row['pi'],row,'native_school_lab_assignment',True)
owned_titles=collections.defaultdict(set);owned_dois=collections.defaultdict(set)
for pi in pis:
    name=pi['pi'];b=bindings.get(name,{})
    pids=set(pi.get('dblp',[]))|set(b.get('dblp',[]));pids-=set(b.get('dblp_drop',[]))
    for pid in pids:
        for pub in db.get(pid,{}).get('pubs',[]):
            if pub.get('type')not in ['article','inproceedings','incollection','book']:continue
            row=dict(title=pub['title'],year=pub.get('year'),doi=next(iter(pub.get('dois',[])),''),dblp='https://dblp.org/rec/'+pub['key'],type=pub['type'])
            if not_a_paper(row):continue
            owned_titles[name].add(norm_title(pub['title']));owned_dois[name].update(ndoi(d)for d in pub.get('dois',[]))
            add(name,row,'independently_bound_DBLP_person_bibliography')
# Source-owned listed entries are distinct from native school-affiliation claims.
owned_records=[]
for file in ['owned-publications.csv','supplement-owned-publications.csv','chapter-gap-publications.csv']:
    if (out/file).exists():
        with(out/file).open()as stream:owned_records.extend(csv.DictReader(stream))
for row in owned_records:
    # Student theses have a separate source export; an authored citation must
    # name the faculty surname before its own parenthesized publication year.
    before=row['citation'].split('('+row['year']+')',1)[0]
    family=toks(row['pi'])[-1]
    if family not in toks(before):continue
    add(row['pi'],row,row.get('attribution_basis')or'named_official_profile_authored_publication_candidate')
    owned_titles[row['pi']].add(norm_title(row['title']));owned_dois[row['pi']].add(ndoi(row['paper_url']))
source=out/'author-source-records.sqlite'
if source.exists():
    con=sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)
    by_orcid=collections.defaultdict(set)
    for pi in pis:
        for orcid in set(pi.get('orcid',[]))|set(bindings.get(pi['pi'],{}).get('orcid',[])):by_orcid[orcid.rsplit('/',1)[-1]].add(pi['pi'])
    pi_map={p['pi']:p for p in pis}
    for(body,)in con.execute('select body from records'):
        work=json.loads(zlib.decompress(body));doi=ndoi(work.get('doi'));title=work.get('title')or work.get('display_name')or''
        if not_a_paper(dict(work,title=title)):continue
        names=set()
        for authorship in work.get('authorships',[]):
            author=authorship.get('author')or{};orc=(author.get('orcid')or'').rsplit('/',1)[-1]
            raw=authorship.get('raw_author_name')or author.get('display_name')or''
            for name in by_orcid.get(orc,set()):
                if any(name_match(n,raw)for n in pi_map[name].get('names',[])+[name]):names.add(name)
        for name in pi_map:
            if (doi and doi in owned_dois[name])or(len(norm_title(title))>=30 and norm_title(title)in owned_titles[name]):names.add(name)
        for name in names:add(name,dict(title=title,year=work.get('publication_year'),doi=doi,oa=work['id'],landing=(work.get('primary_location')or{}).get('landing_page_url')),'retained_author_query_exact_ORCID_or_owned_publication')
    con.close()
variants=collections.defaultdict(list)
for row in rows.values():
    if row['doi']:variants[(row['pi'],row['doi'])].append(row)
for row in rows.values():
    row['metadata_conflict']=bool(row['doi'] and len(variants[(row['pi'],row['doi'])])>1)
fields=['pi','year','title','doi','paper_url','native','metadata_conflict','source_basis']
with(out/'faculty-bibliography.csv').open('w',newline='')as stream:
    writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
    for row in sorted(rows.values(),key=lambda r:(r['pi'],-r['year'],r['title'])):writer.writerow(dict(row,source_basis='; '.join(row['source_basis'])))
with(out/'native-lab-papers.csv').open('w',newline='')as stream:
    writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
    for row in native:
        doi=ndoi(row.get('doi'))
        writer.writerow(dict(pi=row['pi'],year=row['year'],title=row['title'],doi=doi,paper_url=('https://doi.org/'+doi)if doi else row.get('landing')or row.get('oa'),native=True,metadata_conflict=len(variants[(row['pi'],doi)])>1 if doi else False,source_basis='native_school_lab_assignment'))
index=['# TU Wien: papers linked to every retained lab','', f'The 2016–2026 source inventory retains all {len(pis)} original lab records. The current isolated package has {len(qualified_names)} source-qualified PIs; other original records remain visible with an eligibility research hold. Native counts are provisional: the full-paper sample found metadata errors and the batch has not been accepted or canonically installed. The broader bibliography spans affiliations and includes source candidates. Title/year variants with the same DOI are retained and flagged for reconciliation, not counted as distinct verified papers. This inventory does not certify absolute completeness.','', '| Lab | PI eligibility | Provisional native links | Broader source records |','| --- | --- | ---: | ---: |']
for pi in pis:
    name=pi['pi'];slug=re.sub(r'[^a-z0-9]+','-','-'.join(toks(name))).strip('-');mine=sorted([r for r in rows.values()if r['pi']==name],key=lambda r:(-r['year'],r['title']))
    eligibility='source-qualified' if name in qualified_names else 'research hold; original source record retained'
    content=['# '+name,'',f'PI eligibility: {eligibility}.',f"Native TU Wien lab–paper links: **{native_count[name]}**. Broader retained bibliography records: **{len(mine)}**.",'', 'Records below span affiliations. Entries without a native assignment remain broader bibliography or research candidates.','']
    if not mine:content+=['No qualifying 2016–2026 record was identified in the retained sources. The lab and unresolved research remain visible; this is not a claim that the person has no publications.','']
    for row in mine:
        title=row['title'].replace('[','\\[').replace(']','\\]');label='provisional native assignment; metadata batch not accepted'if row['native']else'broader bibliography / candidate'
        if row['metadata_conflict']:label+='; same-DOI title/year variants require reconciliation'
        if any('attribution_inferred' in b for b in row['source_basis']):label+='; faculty attribution inferred from primary conference biography'
        content.append(f"- {row['year']}: [{title}](<{row['paper_url']}>) — {label}")
    (target/(slug+'.md')).write_text('\n'.join(content)+'\n')
    index.append(f"| [{name}](linked-labs/{slug}.md) | {eligibility} | {native_count[name]} | {len(mine)} |")
(out/'all-labs.md').write_text('\n'.join(index)+'\n')
summary=dict(labs=len(pis),source_qualified_pis=len(qualified_names),labs_with_native_papers=len(native_count),native_lab_paper_links=len(native),broader_bibliography_records=len(rows),labs_with_bibliography=sum(any(r['pi']==p['pi']for r in rows.values())for p in pis),bibliography_rows_without_native_assignment=sum(not r['native']for r in rows.values()))
(out/'bibliography-export-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
