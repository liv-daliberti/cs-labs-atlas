"""Merge the complete-window source inventory and review eligible late additions."""
import collections
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P
import school_config as S
from pihier.common import ndoi, norm_title, work_sha
from pihier.papers import not_a_paper
from pihier.periods import contains

OUT=Path(os.environ['STONYBROOK_REPORT'])


def read(path):
    path=Path(path)
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_text())


def rows(name):
    with (OUT/name).open() as f:return list(csv.DictReader(f))


def write(name,data):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)


def main():
    doc=read(OUT/'all-years-api-proposals.json.gz');inventory=rows('papers.csv');sources=rows('source-paper-records.csv');original_count=len(inventory)
    ov=read(P.reviewed_path('census-overrides-school.json','stonybrook',code=OUT.parents[2]));pis={p['pi']:p for p in read(P.data('pis.json','stonybrook'))}
    postpath=P.reviewed_path('post-snapshot-works.json','stonybrook',code=OUT.parents[2]);post=read(postpath) if postpath.exists() else dict(works={})
    review=[]
    native_pis_sha=hashlib.sha256(P.data('pis.json','stonybrook').read_bytes()).hexdigest()
    for p in doc['proposals']:
        w=p['record'];assert work_sha(w)==p['sha256'];assert 2016<=w['publication_year']<=2026
        a=p['authorships'][0];locs=[w.get('primary_location') or {},w.get('best_oa_location') or {}]+(w.get('locations') or [])
        venue=((w.get('primary_location') or {}).get('source') or {}).get('display_name') or (w.get('primary_location') or {}).get('raw_source_name') or ''
        byline=[x.get('raw_author_name') or (x.get('author') or {}).get('display_name') or '' for x in w.get('authorships',[])]
        why=not_a_paper(dict(title=p['title'] or '',doi=ndoi(p['doi']),type=w.get('type'),venue=venue,byline=byline))
        if not why and not (p['title'] or '').strip():why='missing_title'
        if not why and '(invited talk)' in (p['title'] or '').lower():why='invited_talk_needs_full_paper_evidence'
        if not why and p['title']=='Findings from the Pilot Study and Policy Recommendations':why='policy_report_needs_scholarly_paper_review'
        person=pis[p['pi']];o=ov.get(p['pi'],{})
        years={l['year'] for l in person.get('listings',[])}|{int(str(e['observed'])[:4]) for e in o.get('year_proofs',[])}
        supported_periods=[q for q in o.get('periods',[])+person.get('periods',[]) if q.get('start') and contains(q['start'],q.get('end'),w['publication_date'],asof=q.get('asof') or '2026-12-06')=='supported']
        dated=w['publication_year'] in years or bool(supported_periods)
        raws=[r for r in a.get('raw_affiliation_strings',[]) if S.aff_rx('stonybrook').search(r or '')]
        status='held_non_paper_or_genre' if why else 'held_without_appointment_proof' if not dated else 'held_without_raw_school_string' if not raws else 'reviewed_post_snapshot_addition' if p['post_snapshot'] else 'inventory_lead_original_snapshot_must_admit'
        ev=dict(source='OpenAlex reviewed-author query, full 2016-2026 window',source_sha256=p['sha256'],openalex=p['work'],dblp='',identity_status='existing_identifier',review_status=status)
        row=dict(pi=p['pi'],year=str(w['publication_year']),title=p['title'] or '',doi=ndoi(p['doi']),openalex=p['work'],dblp='',venue=venue,type=w.get('type') or '',
                 landing=(w.get('primary_location') or {}).get('landing_page_url') or p['url'],pdf_urls=json.dumps(sorted({l['pdf_url'] for l in locs if l.get('pdf_url')})),
                 identity_status='existing_identifier',affiliation_status='stonybrook_authorship',appointment_status='reviewed_period_or_year_proof' if dated else 'needs_period_review',native='False',
                 author_id=(a.get('author') or {}).get('id') or '',raw_name=a.get('raw_author_name') or '',raw_affiliations=json.dumps(a.get('raw_affiliation_strings',[])),byline=json.dumps(byline),
                 source=ev['source'],source_sha256=p['sha256'],source_evidence=json.dumps([ev]))
        source_matches=[s for s in sources if s['pi']==row['pi'] and s['openalex']==row['openalex'] and s['source']==row['source']]
        if source_matches:source_matches[0].update(row)
        else:sources.append(row)
        matches=[r for r in inventory if r['pi']==row['pi'] and ((r['openalex'] and r['openalex']==row['openalex']) or (r['doi'] and row['doi'] and ndoi(r['doi'])==row['doi']))]
        if not matches:matches=[r for r in inventory if r['pi']==row['pi'] and r['year']==row['year'] and norm_title(r['title'])==norm_title(row['title'])]
        if len(matches)==1:
            r=matches[0];e=json.loads(r['source_evidence'])
            if ev not in e:e.append(ev)
            r['source_evidence']=json.dumps(e);r['openalex']=r['openalex'] or row['openalex']
            if r['affiliation_status']!='stonybrook_authorship':
                for k in ['raw_name','raw_affiliations','author_id','affiliation_status','appointment_status']:r[k]=row[k]
            r['pdf_urls']=json.dumps(sorted(set(json.loads(r['pdf_urls']))|set(json.loads(row['pdf_urls']))))
        elif not matches:
            inventory.append(row)
        # Multiple original versions are retained separately; their individual
        # native admission is resolved by the existing DOI/edition rules.
        if status=='reviewed_post_snapshot_addition':
            summary=dict(author_id=row['author_id'],orcid=(a.get('author') or {}).get('orcid'),raw_author_name=row['raw_name'],position=a.get('author_position'),raw_affiliation=raws[0],institutions=[x.get('display_name') for x in a.get('institutions',[])])
            post.setdefault('works',{})[p['work']+'|'+p['pi']]=dict(pi=p['pi'],work=p['work'],doi=p['doi'],title=p['title'],publication_date=p['publication_date'],created_date=p['created_date'],
                url=p['url'],sha256=p['sha256'],authorships=[summary],record=w,reviewed_by='codex-stonybrook-papers-20261206',reviewed_on='2026-12-06',
                why='Full 2016-2026 author-window review: original response hash, reviewed author ID, compatible PI byline, raw named school affiliation and proved appointment date. Created after the frozen snapshot. Publication title and type reviewed; all regular native quality and edition guards still apply.')
        review.append(dict(pi=p['pi'],work=p['work'],year=w['publication_year'],title=p['title'],type=w.get('type'),status=status,reason=why or '',appointment_evidence=json.dumps(dict(listed_year=w['publication_year'] if w['publication_year'] in years else None,periods=supported_periods,native_pis_sha256=native_pis_sha))))
    inventory.sort(key=lambda r:(r['pi'].lower(),-int(r['year']),r['title']))
    write('papers.csv',inventory);write('source-paper-records.csv',sources);write('all-years-api-review.csv',review)
    summary=rows('lab-summary.csv')
    for r in summary:
        rs=[p for p in inventory if p['pi']==r['pi']];r['recovered_records']=len(rs);r['stonybrook_authorship_records']=sum(p['affiliation_status']=='stonybrook_authorship' for p in rs)
        r['records_with_pdf_links']=sum(bool(json.loads(p['pdf_urls'])) for p in rs);r['identifier_supported_records']=sum(p['identity_status'] not in ['proposed_openalex_identity','name_match_needs_review','unique_dblp_name_needs_review'] for p in rs);r['proposed_identity_records']=len(rs)-r['identifier_supported_records']
    write('lab-summary.csv',summary)
    receipt=read(OUT/'receipt.json');receipt.setdefault('inventory_before_full_window_api',original_count)
    receipt.update(pi_paper_records=len(inventory),source_records=len(sources),identity_statuses=dict(collections.Counter(r['identity_status'] for r in inventory)),
                   distinct_bibliographic_keys=len({r['doi'] or r['openalex'] or r['dblp'] for r in inventory}),records_with_stonybrook_authorship=sum(r['affiliation_status']=='stonybrook_authorship' for r in inventory),records_with_pdf_links=sum(bool(json.loads(r['pdf_urls'])) for r in inventory),
                   full_window_api=dict(window=[2016,2026],pi_targets=len(doc['receipts']),calls=doc['calls'],credits=doc['credits'],novel_source_associations=len(doc['proposals']),review_statuses=dict(collections.Counter(r['status'] for r in review))))
    postpath.write_text(json.dumps(post,indent=1,ensure_ascii=False)+'\n');(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
    print('Full-window inventory',len(inventory),'source associations',len(sources),'review',receipt['full_window_api'])


if __name__=='__main__':main()
