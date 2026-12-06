"""Record reviewed D-0073 additions and merge their leads into the inventory."""
import collections
import csv
import datetime as dt
import json
from pathlib import Path

import atlas_paths as P
from pihier.common import ndoi, norm_title, work_sha

OUT = Path(__file__).resolve().parent


def read_csv(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def write_csv(name, rows):
    with (OUT/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    doc=json.loads((OUT/'late-proposals.json').read_text())
    path=P.reviewed_path('post-snapshot-works.json','tau',code=OUT.parents[2])
    reviewed=json.loads(path.read_text()) if path.exists() else {'works':{}}
    inventory, sources=read_csv('papers.csv'),read_csv('source-paper-records.csv')
    old_count=len(inventory)
    added=[]
    for p in doc['proposals']:
        w=p['record'];assert work_sha(w)==p['sha256']
        assert p['pi'] in ['Amnon Ta-Shma','Felix Abramovich','David Mendlovic','Boaz Patt-Shamir']
        entry=dict(p,reviewed_by='codex-tau-papers-20261206',reviewed_on='2026-12-06',
                   why='D-0073: reviewed current-year work, created after the frozen snapshot; full or explicitly reversed PI name, reviewed author ID and raw Tel Aviv authorship, same-year faculty proof. Original response retained and hash-verified; regular builder type and edition filters still apply.')
        if p['pi']=='David Mendlovic':
            entry['primary_context_url']='https://opg.optica.org/abstract.cfm?uri='+('AIS-2026-ATh1C.5' if p['work'].endswith('7241984810') else '3D-2026-JW1C.4')
            entry['primary_context_review']='Publisher identifies a technical-digest paper with a PDF article and explicitly ties David Mendlovic to the Tel Aviv School of Electrical Engineering.'
        reviewed.setdefault('works',{})[p['work']+'|'+p['pi']]=entry
        a=p['authorships'][0]
        venue=((w.get('primary_location') or {}).get('source') or {}).get('display_name') or (w.get('primary_location') or {}).get('raw_source_name') or ''
        evidence=dict(source='reviewed current-year OpenAlex API response; D-0073',source_sha256=p['sha256'],openalex=p['work'],dblp='',identity_status='existing_identifier')
        locs=[w.get('primary_location') or {},w.get('best_oa_location') or {}]+(w.get('locations') or [])
        row=dict(pi=p['pi'],year=str(w['publication_year']),title=p['title'],doi=ndoi(p['doi']),openalex=p['work'],dblp='',venue=venue,type=w.get('type') or '',
                 landing=(w.get('primary_location') or {}).get('landing_page_url') or p['url'],
                 pdf_urls=json.dumps(sorted({l['pdf_url'] for l in locs if l.get('pdf_url')})),
                 identity_status='existing_identifier',affiliation_status='tau_authorship',appointment_status='listed_year_only',native='False',
                 author_id=a['author_id'],raw_name=a['raw_author_name'],raw_affiliations=json.dumps([a['raw_affiliation']]),
                 byline=json.dumps([x.get('raw_author_name') or (x.get('author') or {}).get('display_name') or '' for x in w.get('authorships',[])]),
                 source=evidence['source'],source_sha256=p['sha256'],source_evidence=json.dumps([evidence]))
        if not any(r['pi']==row['pi'] and r['openalex']==row['openalex'] and r['source']==row['source'] for r in sources):sources.append(row)
        matches=[r for r in inventory if r['pi']==row['pi'] and ((r['openalex'] and r['openalex']==row['openalex']) or (r['doi'] and ndoi(r['doi'])==row['doi']))]
        if not matches:
            matches=[r for r in inventory if r['pi']==row['pi'] and r['year']==row['year'] and norm_title(r['title'])==norm_title(row['title'])]
        if len(matches)==1:
            r=matches[0];ev=json.loads(r['source_evidence'])
            if evidence not in ev:ev.append(evidence)
            r['source_evidence']=json.dumps(ev)
            for k in ['openalex','raw_name','raw_affiliations','author_id','affiliation_status','appointment_status','identity_status']:r[k]=row[k]
            r['pdf_urls']=json.dumps(sorted(set(json.loads(r['pdf_urls']))|set(json.loads(row['pdf_urls']))))
        else:
            assert not matches
            inventory.append(row)
        added.append(dict(pi=p['pi'],work=p['work'],title=p['title'],type=w.get('type'),status='reviewed_for_regular_builder'))
    inventory.sort(key=lambda r:(r['pi'].lower(),-int(r['year']),r['title']))
    write_csv('papers.csv',inventory);write_csv('source-paper-records.csv',sources)
    summary=read_csv('lab-summary.csv')
    for r in summary:
        rs=[p for p in inventory if p['pi']==r['pi']]
        r['recovered_records']=len(rs);r['tau_authorship_records']=sum(p['affiliation_status']=='tau_authorship' for p in rs)
        r['records_with_pdf_links']=sum(bool(json.loads(p['pdf_urls'])) for p in rs)
        r['identifier_supported_records']=sum(p['identity_status'] not in ['proposed_openalex_identity','name_match_needs_review','unique_dblp_name_needs_review'] for p in rs)
        r['proposed_identity_records']=len(rs)-r['identifier_supported_records']
    write_csv('lab-summary.csv',summary)
    receipt=json.loads((OUT/'receipt.json').read_text());receipt.setdefault('inventory_before_late_additions',old_count)
    receipt.update(pi_paper_records=len(inventory),source_records=len(sources),
                   identity_statuses=dict(collections.Counter(r['identity_status'] for r in inventory)),
                   distinct_bibliographic_keys=len({r['doi'] or r['openalex'] or r['dblp'] for r in inventory}),
                   records_with_tau_authorship=sum(r['affiliation_status']=='tau_authorship' for r in inventory),
                   records_with_pdf_links=sum(bool(json.loads(r['pdf_urls'])) for r in inventory),
                   late_additions=dict(checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),reviewed_associations=len(added),calls=doc['calls'],credits=doc['credits'],records=added))
    path.write_text(json.dumps(reviewed,indent=1,ensure_ascii=False)+'\n')
    (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
    (OUT/'late-review.json').write_text(json.dumps(added,indent=2,ensure_ascii=False)+'\n')
    print('Reviewed',len(added),'newer associations; inventory now',len(inventory))


if __name__=='__main__':
    main()
