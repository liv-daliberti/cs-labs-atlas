"""Apply individually read primary appointment passages, preserving document dates."""
import gzip
import json
import os
import re
from pathlib import Path
import atlas_paths as P
OUT=Path(os.environ['USC_REPORT'])
# Each selector below was individually read in the retained original layout.
# The start is the stated first USC faculty rank, never the PhD or postdoc date.
SELECTIONS=[
('Leonard M Adleman','profile/?lname=Adleman','1980',None,r'.{0,200}associate professor \(1980\).{0,300}University of Southern California'),
('Jernej Barbic','profile/?lname=Barbic','2009-08',None,r'He joined the Computer Science Department faculty.{0,160}August 2009'),
('Todd Andrew Brun','profile/?lname=Brun','2003',None,r'He joined the faculty of USC in 2003.{0,130}'),
('Jyo Deshmukh','profile/?lname=Deshmukh','2017-08',None,r'Jyotirmoy V\. Deshmukh joined.{0,130}August 2017'),
('Urbashi Mitra','profile/?lname=Mitra','2001',None,r'She joined the University of Southern California in 2001.{0,180}'),
('Carl F Kesselman','profile/?lname=Kesselman','1997',None,r'Kesselman joined ISI in 1997 as a USC Computer Science Department research associate professor'),
('Yan Liu','profile/?lname=Liu','2010-08',None,r'.{0,100}I joined USC in August 2010'),
('Barath Raghavan','https://raghavan.usc.edu/','2018',None,r'I joined the computer science faculty at USC in 2018'),
('Maryam Shanechi','profile/?lname=Shanechi','2014-07',None,r'She joined USC as Assistant Professor in July 2014'),
('Jong-Shi Pang','profile/?lname=Pang','2013-08',None,r'Jong-Shi Pang joined.{0,230}August 2013'),
('Francisco Valero-Cuevas','profile/?lname=Valero-Cuevas','2007',None,r'In 2007, I joined the faculty.{0,230}Associate Professor'),
('Andres Gomez','https://sites.google.com/usc.edu/gomez','2019',None,r'since 2019 he works in the Department.{0,230}Associate Professor'),
('Christopher Torng','https://ctorng.com','2023',None,r'Academic Appointments University of Southern California.{0,150}Assistant Professor of Electrical and Computer Engineering'),
('Corey E. Baker','CV_updated_2025.pdf','2024-01',None,r'ACADEMIC APPOINTMENTS Jan\. 2024.{0,230}Los Angeles, CA'),
('Erdem Biyik','https://ebiyik.github.io/docs/CV.pdf','2023-08',None,r'.{0,150}Assistant Professor of Computer Science Aug 2023.{0,50}present'),
('Robin Jia','robinjia_cv.pdf','2021-08',None,r'Employment Assistant Professor August 2021.{0,150}University of Southern California'),
('Sai Praneeth Karimireddy','CV_KARIMIREDDY.pdf','2024-08',None,r'University of Southern California 08.2024.{0,200}12.2024\)'),
('Nenad Medvidovic','https://softarch.usc.edu/CV.pdf','1999-01',None,r'2/11 - present Professor.{0,220}1/99 - 3/05 Assistant Professor, USC'),
('Stefanos Nikolaidis','stefanosnikolaidis.net/cv/cv.pdf','2018',None,r'Associate Professor of Computer Science with Tenure.{0,470}2018-2024 School of Engineering'),
('Konstantinos Psounis','cv_1025.pdf','2003-09',None,r'Work UNIVERSITY OF SOUTHERN CALIFORNIA.{0,650}Assistant Professor Sep\. 2003 - Apr\. 2009'),
('Feng Qian','feng-qian.github.io/fengqian.pdf','2023-08',None,r'EMPLOYMENT 08/2023.{0,380}Computer Science'),
('Mukund Raghothaman','r-mukund.github.io/pdf/bio/cv.pdf','2019-08',None,r'University of Southern California.{0,150}Assistant Professor August, 2019.{0,30}Present'),
('Haipeng Luo','haipeng-luo.net/CV_LUO.pdf','2017-07',None,r'EXPERIENCE 02/2023.{0,570}07/2017.{0,140}University of Southern California'),
('Meisam Razaviyayn','CV_Meisam.pdf','2016-08',None,r'Associate Professor \(February 2023.{0,1200}Assistant Professor \(August 2016 - February 2023\).{0,160}USC'),
('Matteo Sesia','cv_matteo_sesia.pdf','2020-06',None,r'Academic Positions University of Southern California.{0,620}tenure-track \(06/2020.{0,20}04/2025\)'),
('Daniel Seita','Daniel_Seita_CV.pdf','2023-08',None,r'EMPLOYMENT \(SINCE PHD\) Assistant Professor August 2023.{0,150}University of Southern California'),
('Vatsal Sharan','Vatsal-Resume.pdf','2021-08',None,r'University of Southern California, Assistant Professor, Computer Science 08/2021.{0,30}present'),
('Gaurav Sukhatme','Gaurav_Sukhatme_Academic_CV','1997-12',None,r'Academic \(USC Viterbi School of Engineering\).{0,160}Dec 97 - current'),
('Stephen Tu','https://stephentu.github.io/cv.pdf','2024',None,r'Employment History 2024.{0,250}University of Southern California'),
('Jesse Thomason','jesse_thomason_cv.pdf','2021','2026',r'Georgia Institute of Technology, Associate Professor 2026.{0,160}University of Southern California, Assistant Professor 2021.{0,10}2026'),
('Yasemin Copur-Gencturk','Yasemin-Copur-Gencturk-CV-2026.pdf','2018',None,r'PROFESSIONAL APPOINTMENTS Professor, University of Southern California.{0,700}Research Professor, University of Southern California 2016 - 2018'),
('Lan Luo','lan_luo.cv_-_lan_luo_id73yu17js.pdf','2005',None,r'Employment University Southern California.{0,700}Assistant Professor of Marketing, 2005.{0,10}2014'),
('Peng Shi','peng_shi.pengshi_cv_2026','2017',None,r'.{0,250}Associate Professor, Operations Management Group.{0,450}Assistant Professor, Operations Management Group, DSO Department 2017.{0,10}2026'),
('Hanna Damasio','https://dornsife.usc.edu/profile/hanna-damasio/','2005-07-01',None,r'Tenure Track Appointments University Professor.{0,550}University of Southern California, 07/01/2005.{0,20}'),
]
def main():
    index=json.loads((OUT/'primary-source-index.json').read_text())['sources']
    path=P.reviewed_path('census-overrides-school.json','usc',code=OUT.parents[2]);ov=json.loads(path.read_text());review=[];missing=[]
    SELECTIONS.extend([
('Joon-Ho Choi','https://joonhoc2.wixsite.com/personal','2012',None,r'2012-PRESENT Associate Professor Assistant Professor \(2012-2019\).{0,100}UNIVERSITY OF SOUTHERN CALIFORNIA'),
('Angela Zhou','https://angelamzhou.github.io/assets/pdf/cv.pdf','2022-06',None,r'POSITIONS Assistant Professor, USC Marshall Data Science & Operations 2022-'),
('Greys Sošić','greys_soi.cv_25_04','2002',None,r'ACADEMIC EXPERIENCE.{0,900}Assistant Professor, USC Marshall School of Business 2002.{0,10}2009'),
('Laurent Itti','profile/?lname=Itti','2000',None,r'his Ph\.D\..{0,140}in 2000\. He has since then been an Assistant, Associate, and now Full Professor.{0,150}University of Southern California'),
('Shahram Ghandeharizadeh','profile/?lname=Ghandeharizadeh','1990',None,r'Shahram Ghandeharizadeh received.{0,230}in 1990\. Since then, he has been on the faculty at the University of Southern California'),
('Keith M. Chugg','http://csi.usc.edu/chugg/','1996','2025-12',r'I retired from USC in December, 2025.{0,650}USC since 1996')])
    SELECTIONS.extend([
('Evi Micha','https://evi-micha.github.io/Evi_CV.pdf','2024-08',None,r'Appointments Aug 2024 - Assistant Professor Department of Computer Science University of Southern California'),
('Willie Neiswanger','https://willieneis.github.io/pdf/cv_neiswanger.pdf','2024-01',None,r'Current University of Southern California.{0,200}January 2024.{0,10}Present'),
('Xiang Ren','https://shanzhenren.github.io/CV_XiangRen.pdf','2018-02',None,r'Employment History University of Southern California.{0,650}ASSISTANT PROFESSOR, COMPUTER SCIENCE DEPARTMENT 02/ 2018 - 03/2023')])
    native={p['pi']:p for p in json.loads((OUT/'native-before/pis.json').read_text())}
    for pi,url,start,end,rx in SELECTIONS:
        sources=[x for x in index if x['pi']==pi and url in x['url']]
        found=[]
        for s in sources:
            doc=json.load(gzip.open(OUT/s['source_file'],'rt'));text=' '.join(doc['layout_text'].split());m=re.search(rx,text,re.I)
            if m:found.append((s,doc,m.group()))
        if not found:missing.append(dict(pi=pi,url=url,pattern=rx));continue
        s,doc,quote=found[0]
        date=(s['pdf_metadata'].get('ModDate')or s['pdf_metadata'].get('CreationDate')or doc.get('observed')or'')[:10]
        if pi=='Greys Sošić':date='2025-04'  # Explicit April2025 CV header predates the later PDF modification.
        if not re.fullmatch(r'\d{4}-\d\d(?:-\d\d)?',date):missing.append(dict(pi=pi,reason='No original document/observation date'));continue
        evidence=dict(url=s['url'],sha256=s['sha256'],quote=quote,kind='end_retired'if pi=='Keith M. Chugg'else'end_moved'if end else'faculty_start',reviewed_by='codex-usc-papers-20261207',reviewed_on='2026-12-07',original_file=s['source_file'])
        period=dict(start=start,end=end,asof=date,evidence=[evidence],reviewed='codex-usc-papers-20261207 individually read primary faculty chronology',why='Explicit USC faculty appointment or successive rank chronology in the retained primary source. Original start/end precision and PDF document date preserved; an old document is not projected to the retrieval year. Independent research-PI grant eligibility remains binding.')
        if pi in ['Angela Zhou','Joon-Ho Choi']:
            other=next(x for x in index if x['pi']==pi and ('2024.1.9'in x['url']if pi=='Angela Zhou'else '/profile/'in x['url']))
            body=' '.join(json.load(gzip.open(OUT/other['source_file'],'rt'))['layout_text'].split())
            pattern=r'Assistant Professor, USC Marshall Data Science & Operations June 2022-'if pi=='Angela Zhou'else r'Joon-Ho Choi is a tenured Professor of Architecture at the University of Southern California \(USC\)'
            match=re.search(pattern,body);assert match,('Additional exact role chronology proof missing',pi)
            period['evidence'].append(dict(url=other['url'],sha256=other['sha256'],quote=match.group(),kind='faculty_start'if pi=='Angela Zhou'else'current_faculty_role',reviewed_by='codex-usc-papers-20261207',reviewed_on='2026-12-07',original_file=other['source_file']))
            period['why']+=' The older source supplies the explicit start/month; the separate current source independently supplies the continuing faculty role. The document dates are retained individually.'
        period['source_document_asof']=(s['pdf_metadata'].get('ModDate')or s['pdf_metadata'].get('CreationDate')or'')[:10]or None
        if pi=='Greys Sošić':period['source_document_asof']='2025-04'
        # A separately captured current named ladder-faculty card is new role evidence.
        # It can corroborate an explicitly ongoing same-school appointment; no bounded
        # departure is extended and the CV's own original date stays independently recorded.
        current=[v for v in native[pi]['listings']if v.get('year')==2026 and v.get('rank')=='ladder']if not end else[]
        if current:
            card=current[0];original=next(x for x in index if x['url']==card['url']and x['sha256']==card['sha256'])
            current_doc=json.load(gzip.open(OUT/original['source_file'],'rt'));current_date=(current_doc.get('observed')or'')[:10]
            from pihier.common import norm_title
            assert norm_title(card['quote'])in norm_title(current_doc['layout_text']),('Current faculty card passage missing',pi)
            assert current_date.startswith('2026-')and len(current_date)==10,('Current role source date missing',pi)
            period['asof']=current_date if '.pdf'in s['url'].lower()and not period['source_document_asof']else max(date,current_date)
            period['evidence'].append(dict(url=card['url'],sha256=card['sha256'],quote=card['quote'],observed=current_date,kind='current_faculty_listing',reviewed_by='codex-usc-papers-20261207',reviewed_on='2026-12-07',original_file=original['source_file']))
            period['why']+=' A separately retained2026named ladder-faculty listing independently corroborates continuing USC faculty service. This current role proof supplies the newer endpoint; it does not redocument the older CV.'
        target=ov.setdefault(pi,{}).setdefault('periods',[])
        target[:]=[x for x in target if not(x.get('start')==start and x.get('end')==end and x.get('reviewed')==period['reviewed'])]
        target.append(period)
        review.append(dict(pi=pi,**period))
    path.write_text(json.dumps(ov,indent=1,ensure_ascii=False)+'\n');(OUT/'faculty-history-review.json').write_text(json.dumps(dict(periods=review,unresolved_selectors=missing),indent=2,ensure_ascii=False)+'\n');print('Read primary faculty periods',len(review),'unresolved selectors',json.dumps(missing,ensure_ascii=False))
if __name__=='__main__':main()
