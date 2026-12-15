"""Propose exact professor-role years from retained dated Hariri reports."""
import hashlib
import json
import pymupdf

import atlas_paths as P
import census_overrides as CO
import cs_related_school as CR
import stage_gate as G

root=P.SCRATCH/'bu-s34-papers-20261215'
sources=root/'appointment-sources'
configs=[(2023,'bc7094','https://www.bu.edu/hic/files/2024/06/Annual-Report_FY23.pdf'),(2024,'ca8746','https://www.bu.edu/hic/files/2024/10/Hariri-Institute-FY24-Annual-Report.pdf'),(2025,'73858','https://www.bu.edu/hic/files/2025/11/Hariri-Institute-FY25-Annual-Report.pdf')]
people=G.pis_of('bu');ov=CO.section('bu');out=[]
for year,prefix,url in configs:
    pdf=next(sources.glob(prefix+'*.pdf'));document=pymupdf.open(pdf)
    pages=[(i+1,' '.join(page.get_text().split())) for i,page in enumerate(document) if any(h in ' '.join(page.get_text().split()) for h in ['HARIRI FACULTY AFFILIATES','RESEARCH AFFILIATES'])]
    assert pages, prefix
    pages=[(i+1,' '.join(document[i].get_text().split())) for i in range(min(i for i,_ in pages)-1,max(i for i,_ in pages))]
    text=' '.join(t for _,t in pages);sha=hashlib.sha256(pdf.read_bytes()).hexdigest()
    for pi in people:
        if year in pi.get('years_listed',[]):continue
        name=pi['name'];names=list(dict.fromkeys([name]+pi.get('aliases',[])+ov.get(name,{}).get('aliases',[])))
        hits=[h for h in CR.faculty_evidence([('HIC',url,sha,str(year),text)],names) if h['ladder']]
        if hits:
            h=hits[0]
            out.append(dict(name=name,year=year,url=url,sha256=sha,quote=h['quote'],observed=str(year),rank='ladder',kind='dated_official_annual_report',appointment_role_proven=True,source_path=str(pdf)))
(root/'annual-role-point-proposals.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
for row in out:print(row['year'],row['name'],':',row['quote'][:180])
print('PROPOSED',len(out),'role points for',len({r['name'] for r in out}),'PIs; no scientific inputs changed')
