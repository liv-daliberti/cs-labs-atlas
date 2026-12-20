"""Read-only same-thesis identity/date chains; no cross-lab or global identity merge."""
import gzip
import hashlib
import json
import re
import unicodedata

import atlas_paths as P

BASE=P.SCRATCH/'epfl-stage06-20261219'


def title_key(title):
    return ' '.join(re.findall('[a-z0-9]+',''.join(c for c in unicodedata.normalize('NFKD',title.lower())if not unicodedata.combining(c))))


def doctoral_doi(value):
    m=re.search(r'10\.5075/epfl-thesis-\d+',str(value),re.I)
    return m[0].lower()if m else None


def main():
    inv=json.loads((BASE/'legacy-date-class-inventory.json').read_text())
    collection_path=P.data('collection.json.gz','epfl');raw=collection_path.read_bytes();collection=json.loads(gzip.decompress(raw))
    titles={}
    for w in collection['works'].values():
        doi=doctoral_doi(w.get('doi')or w.get('url'))
        if doi:titles.setdefault(title_key(w['title']),set()).add(doi)
    by_doi={}
    for fact in inv['all_owned_facts']:
        doi=doctoral_doi(fact.get('anchor_href'))
        if doi:by_doi.setdefault(doi,[]).append(fact)
    cases=[];held=[]
    for row in inv['rows']:
        if any(f['years']for f in row['matched_facts']):continue
        chains=[]
        for relation in row['legacy_relations']:
            if relation['type']!='thesis_adviser':continue
            matches=titles.get(title_key(relation.get('role')or''),set())
            if len(matches)!=1:continue
            doi=next(iter(matches));primary=[f for f in by_doi.get(doi,[])if f['pi']==row['pi']]
            dated=[f for f in by_doi.get(doi,[])if f['role']=='phd_alumnus'and f['years']and 2016<=f['years'][0]<=2026 and f['years'][0]<=(f['source'].get('capture_year')or 0)]
            if not primary or not dated:continue
            years={tuple(f['years'])for f in dated}
            if len(years)!=1:
                held.append(dict(pi=row['pi'],student=row['student'],name=row['name'],doi=doi,reason='Conflicting explicit doctoral years',facts=dated));continue
            primary.sort(key=lambda f:f['source'].get('capture_sort',''),reverse=True)
            dated.sort(key=lambda f:(f['pi']==row['pi'],f['source'].get('capture_sort','')),reverse=True)
            chains.append(dict(doi=doi,existing_context_thesis_title=relation['role'],existing_context_sources=relation['sources'],
                original_context_bytes_not_reverified_by_this_chain=True,primary_owned_thesis_anchor=primary[0],dated_owned_same_thesis_anchor=dated[0],
                identity_scope='existing_same_PI_record_only_no_global_alias_merge',years=list(next(iter(years)))))
        if chains:
            cases.append(dict(pi=row['pi'],student=row['student'],name=row['name'],chains=chains))
    uses={}
    for case in cases:
        for chain in case['chains']:uses.setdefault((case['pi'],chain['doi']),set()).add(case['student'])
    approved_candidates=[]
    for case in cases:
        if any(len(uses[case['pi'],c['doi']])>1 for c in case['chains']):
            held.append(dict(case,reason='Multiple existing same-PI records bind one thesis; independent identity review required'))
        else:approved_candidates.append(case)
    out=BASE/'proposed-doctoral-doi-date-bridges.json'
    out.write_text(json.dumps(dict(read_only=True,source_facts_only=True,collection_sha256=hashlib.sha256(raw).hexdigest(),
        candidates=approved_candidates,held=held,qualification='Exact existing context title -> unique indexed thesis DOI -> owned same-PI anchor -> explicit dated same-thesis EPFL doctoral anchor. Missing original context bytes are not claimed recovered; no store decision or global alias merge.'),indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(dict(output=str(out),candidates=len(approved_candidates),held=len(held))))


if __name__=='__main__':main()
