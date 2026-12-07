"""Individually read remaining primary roles and bounded Lu publication originals."""
import gzip
import hashlib
import json
import os
import re
from pathlib import Path
import atlas_paths as P
from pihier.common import work_sha

OUT = Path(os.environ['USC_REPORT'])
SESSION = 'codex-usc-papers-20261207'

def main():
    index = json.loads((OUT/'primary-source-index.json').read_text())['sources']
    def source(pi, fragment, pattern):
        s = next(s for s in index if s['pi']==pi and fragment in s['url'])
        d = json.load(gzip.open(OUT/s['source_file'],'rt'))
        assert hashlib.sha256(__import__('base64').b64decode(d['raw_base64'])).hexdigest()==s['sha256']
        match = re.search(pattern,' '.join(d['layout_text'].split()),re.I)
        assert match, (pi, fragment, pattern)
        e = dict(url=s['url'],sha256=s['sha256'],quote=match.group(),kind='faculty_start',original_file=s['source_file'],reviewed_by=SESSION,reviewed_on='2026-12-07')
        date = (s['pdf_metadata'].get('ModDate') or s['pdf_metadata'].get('CreationDate') or '')[:10]
        return s,d,e,date
    path=P.reviewed_path('census-overrides-school.json','usc',code=OUT.parents[2])
    ov=json.loads(path.read_text());reviews=[]
    for pi,frag,start,rx in [
        ('Andy Nealen','nealen.net/cv.pdf','2019-05',r'Associate Professor of Cinematic Arts.{0,70}\(May 2019.{0,25}November 2019\)'),
        ('Hamid Nazerzadeh','nazerzadeh_cv.pdf','2011',r'Employment Marshall School of Business.{0,520}Assistant Professor, Department of Data Sciences and Operations\. 2011.{0,5}2016')]:
        s,d,e,date=source(pi,frag,rx);assert re.fullmatch(r'\d{4}-\d{2}-\d{2}',date)
        period=dict(start=start,end=None,asof=date,source_document_asof=date,evidence=[e],reviewed=SESSION+' individually read remaining chronology',why='Explicit permanent USC faculty rank chronology. Document date preserved. Nealen visiting appointment before May2019 is not treated as permanent service; Nazerzadeh old CV is not projected beyond May2021 and industry employment does not imply departure.')
        target=ov.setdefault(pi,{}).setdefault('periods',[]);target[:]=[x for x in target if x.get('reviewed')!=period['reviewed']];target.append(period);reviews.append(dict(pi=pi,**period))
    pi='Xin Tong'
    old,doc,e,_=source(pi,'01192018public-1.pdf',r'Appointments 1/2013.{0,15}Present Assistant Professor Department of Data Sciences and Operations Marshall School of Business University of Southern California')
    current,doc,ce,_=source(pi,'personnel/xin-tong',r'Xin Tong Associate Professor of Data Sciences and Operations')
    asof=doc['observed'][:10];assert asof.startswith('2026-');ce['kind']='current_faculty_role';ce['observed']=asof
    period=dict(start='2013-01',end=None,asof=asof,source_document_asof=None,evidence=[e,ce],reviewed=SESSION+' individually read remaining chronology',why='Explicit January2013 faculty start in older CV; separate current official Marshall named Associate Professor profile corroborates continuing USC faculty role in2026. Old CV date remains unknown; filename and retrieval do not date it.')
    target=ov.setdefault(pi,{}).setdefault('periods',[]);target[:]=[x for x in target if x.get('reviewed')!=period['reviewed']];target.append(period);reviews.append(dict(pi=pi,**period))
    pi='Timothy M. Pinkston'
    s,d,e,_=source(pi,'open-the-door-then',r'November 23, 2026.{0,250}Timothy Pinkston.{0,3500}returning full-time to the faculty ranks')
    e.update(observed='2026-11-23',kind='faculty_listing:contemporaneous_primary_role',rank='ladder')
    target=ov.setdefault(pi,{}).setdefault('year_proofs',[]);target[:]=[x for x in target if x.get('url')!=e['url']];target.append(e);reviews.append(dict(pi=pi,year_proof=e))
    # Each USC press article explicitly names Tambe as a USC professor in its own year.
    # These are role observations, not appointment-start or award-date inferences.
    records=json.loads((OUT/'primary-record-captures.json').read_text())
    for r in records:
        assert r['status']==200 and r.get('source_file'),r
        d=json.load(gzip.open(OUT/r['source_file'],'rt'));text=' '.join(d['layout_text'].split())
        assert 'Milind Tambe'in text
        year=re.search(r'/news/(\d{4})/',r['url']).group(1)
        rx={
            '2016':r'Milind Tambe.{0,160}Helen N\. and Emmett H\. Jones Professor at the USC Viterbi School of Engineering',
            '2017':r'Milind Tambe.{0,100}Helen N\. and Emmett H\. Jones Professor at the USC Viterbi School of Engineering',
            '2018':r'.{0,140}USC Viterbi Professor Milind Tambe.{0,150}'
        }[year]
        m=re.search(rx,text,re.I);assert m,(year,'Missing explicit named USC professor passage')
        date={'2016':'2016-10-13','2017':'2017-10-11','2018':'2018-05-01'}[year]
        assert date[:4]==year
        e=dict(url=r['url'],sha256=r['sha256'],quote=m.group(),observed=date,kind='faculty_listing:contemporaneous_primary_role',rank='ladder',original_file=r['source_file'],reviewed_by=SESSION,reviewed_on='2026-12-07')
        target=ov.setdefault('Milind Tambe',{}).setdefault('year_proofs',[]);target[:]=[x for x in target if x.get('url')!=e['url']];target.append(e);reviews.append(dict(pi='Milind Tambe',year_proof=e))
    path.write_text(json.dumps(ov,indent=1,ensure_ascii=False)+'\n')
    (OUT/'remaining-faculty-history-review.json').write_text(json.dumps(reviews,indent=2,ensure_ascii=False)+'\n')
    # Proper rare-name bylines and distinctive iPodia/design program ownership corroborate
    # these individually inspected works. The mixed unassigned DBLP232/7936 stays unbound.
    pi='Stephen Chih-Yang Lu'
    s,d,e,_=source(pi,'profile/?lname=Lu',r'Stephen Chih-Yang Lu.{0,130}Professor of Industrial and Systems Engineering')
    text=' '.join(d['layout_text'].split());program=re.search(r'At USC, he created.{0,350}classrooms-without-borders.{0,30}',text);assert program
    checkpoint=OUT/'takeover-author-responses'/(hashlib.sha256(pi.encode()).hexdigest()[:20]+'.json.gz')
    records=json.load(gzip.open(checkpoint,'rt'))['records']
    held={'W2282366382','W2604591094','W2948897012','W2549915116','W2601626091'}
    retained=[w for w in records.values()if w['id'].rsplit('/',1)[-1]not in held]
    assert len(retained)==30
    targets=json.loads((OUT/'query-targets.json').read_text());decisions=json.loads((OUT/'review-decisions.json').read_text())
    for p in targets:
        if p['pi']in[pi,'Stephen Lu']:
            p['reviewed_source_work_ids']=sorted(w['id']for w in retained)
            p['identity_review_status']='individually_reviewed_originals_with_primary_program_context'
            decisions[p['pi']]['why']+=' The separate proper A5102096635 cluster was read in full: rare C.-Y. bylines and distinctive iPodia/design program ownership match the primary ISE bio. Thirty original works are explicitly enumerated; five ASEE entries with uncertain or contradicted provider years are held. Unassigned DBLP232/7936 remains unbound.'
    (OUT/'query-targets.json').write_text(json.dumps(targets,indent=2,ensure_ascii=False)+'\n');(OUT/'review-decisions.json').write_text(json.dumps(decisions,indent=2,ensure_ascii=False)+'\n')
    review=json.loads((OUT/'owned-publication-review.json').read_text());review=[x for x in review if x.get('support_kind')!='individually_reviewed_primary_program_context']
    review.append(dict(pi=pi,url=s['url'],sha256=s['sha256'],support_kind='individually_reviewed_primary_program_context',quote=e['quote']+' '+program.group(),original_file=s['source_file'],source_status='Retained exact primary original; individual full-window source originals inspected',reviewed_works=[dict(id=w['id'],title=w['title'],doi=w.get('doi'),source_sha256=work_sha(w))for w in retained],held_metadata_year_ids=sorted(held),why='Corrected conflation of mixed DBLP candidate pool with the distinct coherent API cluster; exact work restriction retained rather than trusting future cluster contents. Appointment and genre checks are independent. ASEE2014 comparison paper independently contradicts provider2020 year; remaining older ASEE dates conservatively held.'))
    (OUT/'owned-publication-review.json').write_text(json.dumps(review,indent=2,ensure_ascii=False)+'\n')
    print('Additional reviewed roles',len(reviews),'Lu explicit originals',len(retained),flush=True)

if __name__=='__main__':main()
