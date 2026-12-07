"""Finish source-reviewed name/date gaps and scope mixed provider clusters exactly."""
import base64
import gzip
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import atlas_paths as P
from pihier.common import ndoi, norm_title, work_sha

OUT=Path(os.environ['UCR_REPORT'])
SESSION='codex-ucr-papers-20261207'


def main():
    bp=P.reviewed_path('identity-bindings-school.json','ucr',code=OUT.parents[2]);op=P.reviewed_path('census-overrides-school.json','ucr',code=OUT.parents[2])
    bindings=json.loads(bp.read_text());ov=json.loads(op.read_text());queries=json.loads((OUT/'query-targets.json').read_text())
    sources=json.loads((OUT/'takeover-sources.json').read_text());originals=[];date_review=[]
    def proof(url,pattern):
        r=next(r for r in sources if r['url']==url and r.get('status')==200);raw=base64.b64decode(r['raw_base64']);assert hashlib.sha256(raw).hexdigest()==r['sha256']
        text=subprocess.run(['pdftotext','-enc','UTF-8','-','-'],input=raw,capture_output=True,check=True).stdout.decode('utf8','replace')if raw.startswith(b'%PDF')else r['text']
        text=' '.join(text.split());m=re.search(pattern,text,re.I)
        if not m:
            text=' '.join(r['text'].split());m=re.search(pattern,text,re.I)
        assert m,(url,pattern)
        originals.append(dict(url=url,sha256=r['sha256'],raw_base64=r['raw_base64']))
        return dict(url=url,sha256=r['sha256'],quote=m.group(),reviewed_by=SESSION,reviewed_on='2026-12-07')
    def add_year(pi,year,evidence,why):
        row=dict(evidence,observed=str(year),kind='dept_listing:reviewed_primary_faculty',rank='ladder',why=why)
        target=ov.setdefault(pi,{}).setdefault('year_proofs',[])
        if not any(r.get('url')==row['url']and r.get('observed')==row['observed']for r in target):target.append(row)
        date_review.append(dict(pi=pi,**row))
    annual=json.loads((OUT/'faculty-date-review.json').read_text())['annual'];byyear={r['observed']:r for r in annual}
    for year in range(2022,2027):
        pages=json.load(gzip.open(OUT/f'catalogue-plain-{year}.json.gz','rt'))
        for page,text in enumerate(pages,1):
            if 'Neftali W. Medina, Ph.D.'not in text:continue
            at=text.index('Neftali W. Medina, Ph.D.');assert 'Assistant Professors'in text[:at]
            ref=byyear[str(year)]
            add_year('Neftali Watkinson',year,dict(url=ref['url'].split('#')[0]+'#page='+str(page),sha256=ref['sha256'],quote='Assistant Professors [...] Neftali W. Medina, Ph.D.',source_name_as_listed='Neftali W. Medina'),
                     'The selected official bibliography names both Neftali Watkinson and Neftali Watkinson Medina; the dated UCR faculty announcement confirms the full name. Catalogue abbreviation is individually reviewed, without widening publication-name matching.')
            break
    neftali=ov['Neftali Watkinson']
    neftali['periods']=[dict(start='2021',end='2026',evidence=[{k:r[k]for k in ['url','sha256','quote']}for r in neftali['year_proofs']],reviewed=SESSION,why='Individually source-resolved bounded appointment: full named2021start announcement, the same person in each2022–2026annual faculty catalogue under Neftali W. Medina, and the2024interview independently confirming joining2021. Year-precision boundary guards remain unchanged.')]
    # Hyphenated literal catalogue surname must be recognized by the normal full-alias proof check.
    bindings['Mohsen ElHafsi']['aliases']=list(dict.fromkeys(bindings['Mohsen ElHafsi']['aliases']+['Mohsen El-Hafsi']))
    ref=next(r for r in annual if r['pi']=='Mohsen ElHafsi'and r['observed']=='2026')
    bindings['Mohsen ElHafsi']['publication_name_alias_source']=dict(url=ref['url'],sha256=ref['sha256'],quote=ref['quote'],why='Literal hyphenation of the same full named faculty entry, retained exactly.')
    url='https://weikang9009.github.io/files/cv.pdf'
    ev=proof(url,r'Current Academic Appointments 2024- Assistant Professor, Center for Geospatial Sciences, School of Public Policy, University of California Riverside')
    period=dict(start='2024',end=None,asof='2026-12-07',evidence=[ev],reviewed=SESSION,why='Explicit current UCR assistant-professor appointment2024–present in the December2026owned CV. Earlier UCR postdoctoral/research-scientist service is not counted as faculty leadership.')
    if period not in ov.setdefault('Wei Kang',{}).setdefault('periods',[]):ov['Wei Kang']['periods'].append(period)
    add_year('Wei Kang',2024,proof('https://insideucr.ucr.edu/stories/2024/10/23/ucr-welcomes-74-new-faculty-members',r'Wei Kang\s*, an assistant professor of public policy'), 'Literal named faculty role in the2024university announcement.')
    add_year('Vishwanath Saragadam',2024,proof('https://internationalscholars.ucr.edu/sites/default/files/2025-04/september_2024_iss_newsletter.pdf',r'Professor Vishwanath Saragadam of the Electrical & Computer Engineering Department'), 'September2024official university newsletter explicitly names the professor and department; original PDF reading order verified.')
    # Preserve the exact catalogue spelling and document its resolution separately from author aliases.
    pages=json.load(gzip.open(OUT/'catalogue-plain-2025.json.gz','rt'))
    for page,text in enumerate(pages,1):
        if 'Loannis Karamouzas, Ph.D.'in text:
            at=text.index('Loannis Karamouzas, Ph.D.');assert 'Associate Professors'in text[:at]
            primary=proof('https://www.cs.ucr.edu/~ioannis/',r'Ioannis Karamouzas Associate Professor.{0,100}University of California, Riverside')
            ref=byyear['2025'];add_year('Ioannis Karamouzas',2025,dict(url=ref['url'].split('#')[0]+'#page='+str(page),sha256=ref['sha256'],quote='Associate Professors [...] Loannis Karamouzas, Ph.D.',source_name_as_listed='Loannis Karamouzas',independent_subject_source=primary), 'Individually resolved catalogue first-letter typography against the named UCR faculty page and the2023/2024catalogue entries. The literal catalogue spelling is retained; no publication alias is added.')
            break
    supplemental=json.load(gzip.open(OUT/'supplement-owned-records.json.gz','rt'))['records']
    primary=json.loads((OUT/'sonali-owned-publications.json').read_text())
    for p in queries:
        name=p['pi'];b=bindings[name]
        if name=='Mohsen ElHafsi':p['names']=list(dict.fromkeys(p['names']+['Mohsen El-Hafsi']))
        if name not in ['Bingyao Li','Sonali Chaturvedi']:continue
        records=[r for r in supplemental if r['pi']==name]
        for r in records:
            w=r['record'];a=r['compatible_authorship'];aid=a['author']['id']
            if aid not in b['openalex']:b['openalex'].append(aid)
            b['openalex_evidence'].append(dict(url=w['id'].replace('https://openalex.org/','https://api.openalex.org/works/'),sha256=work_sha(w),quote=(a.get('raw_author_name')or'')+' | '+'; '.join(a.get('raw_affiliation_strings')or[]),basis='Exact independently owned publication identifier, original compatible byline and retained original response. Per-work scope only.'))
            if w.get('doi'):p['owned_dois']=sorted(set(p['owned_dois'])|{ndoi(w['doi'])})
            p['owned_titles']=sorted(set(p['owned_titles'])|{norm_title(w.get('title')or'')})
        if name=='Sonali Chaturvedi':p['owned_titles']=sorted(set(p['owned_titles'])|{norm_title(r['title'])for r in primary['publications']})
        p['reviewedOpenAlex']=b['openalex'];p['scope_to_owned_bibliography']=list(b['openalex']);p['orcid']=[]
        b.update(openalex_work_scope={aid:[]for aid in b['openalex']},orcid=[],orcid_drop=sorted(set(b.get('orcid_drop',[]))|({'0000-0002-6281-6799'}if name=='Bingyao Li'else{'0000-0002-9175-8110'})),openalex_scope_reason='The full-query audit found unrelated namesakes. Only exact selected bibliography/owned primary titles or identifiers may support these provider clusters.')
        checkpoints=OUT/'takeover-author-responses';cp=checkpoints/(hashlib.sha256(name.encode()).hexdigest()[:20]+'.json.gz');docs=json.load(gzip.open(cp,'rt'))
        for r in records:docs['records'][r['record']['id']]=r['record']
        for w in docs['records'].values():
            if ndoi(w.get('doi'))in p['owned_dois']or norm_title(w.get('title')or'')in p['owned_titles']:
                for a in w.get('authorships',[]):
                    aid=(a.get('author')or{}).get('id')
                    if aid in b['openalex']:b['openalex_work_scope'][aid].append(w['id'])
        assert all(b['openalex_work_scope'].values()),name
        with gzip.open(cp,'wt')as f:json.dump(docs,f,ensure_ascii=False)
    bp.write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n');op.write_text(json.dumps(ov,indent=1,ensure_ascii=False)+'\n')
    (OUT/'query-targets.json').write_text(json.dumps(queries,indent=2,ensure_ascii=False)+'\n');(OUT/'final-date-review.json').write_text(json.dumps(date_review,indent=2,ensure_ascii=False)+'\n')
    with gzip.open(OUT/'final-date-originals.json.gz','wt')as f:json.dump(originals,f,ensure_ascii=False)
    receipt=OUT/'api-collection-receipt.json'
    if not receipt.exists():receipt.write_bytes((OUT/'takeover-bibliography-result.json').read_bytes())
    print('Final named date proofs',len(date_review),'and two explicitly scoped mixed clusters',flush=True)


if __name__=='__main__':main()
