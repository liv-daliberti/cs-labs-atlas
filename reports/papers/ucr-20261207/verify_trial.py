"""Validate isolated additions and preserve the complete original native package."""
import gzip, hashlib, json, os, subprocess
from pathlib import Path
import atlas_paths as P
OUT=Path(os.environ['UCR_REPORT'])
def read(p):return json.loads(Path(p).read_text())
def papers(p):return [json.loads(l) for l in gzip.open(p,'rt') if l.strip()]
def main():
    baseline=read(OUT/'baseline-files.json')
    for name,e in baseline.items():
        assert hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256'],('Canonical baseline changed',name)
    old=read(baseline['pis.json']['path']);new=read(P.data('pis.json','ucr'))
    assert len(new)==len(old)>0 and {p['pi'] for p in old}=={p['pi'] for p in new}
    a=papers(baseline['lab_papers.jsonl.gz']['path']);b=papers(P.data('lab_papers.jsonl.gz','ucr'))
    key=lambda r:(r['pi'],r.get('oa'),r.get('work'))
    identifiers={(r['pi'],r.get('oa')) for r in b if r.get('oa')}|{(r['pi'],e.get('oa')) for r in b for e in r.get('editions',[]) if e.get('oa')}
    assert all((r['pi'],r['oa']) in identifiers if r.get('oa') else key(r) in {key(n) for n in b} for r in a), 'Every original association must remain native or explicitly retained as its edition'
    first=papers(OUT/'trial-before-api/lab_papers.jsonl.gz')
    assert all((r['pi'],r['oa'])in identifiers for r in first), 'A first-trial association disappeared without a retained native edition'
    edition_preserved=[r['oa'] for r in a if r.get('oa') and key(r) not in {key(n) for n in b}]
    assert read(baseline['students.json']['path'])==read(P.data('students.json','ucr'))
    assert papers(baseline['student_papers.jsonl.gz']['path'])==papers(P.data('student_papers.jsonl.gz','ucr'))
    subprocess.run([str(P.PY),str(P.TOOLS/'validate.py'),'ucr','--json',str(OUT/'trial-validation.json')],check=True)
    bindings=read(P.data('identity-bindings-school.json','ucr'))
    P.reviewed_path('identity-bindings-school.json','ucr',code=OUT.parents[2]).write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n')
    result=dict(school='ucr',faculty_preserved=len(new),original_paper_links_preserved=len(a),first_trial_links_preserved=len(first),all_students_and_links_preserved=True,
        canonical_inputs_unchanged=True,original_ids_retained_as_editions=edition_preserved,pi_paper_links=len(b),labs_with_papers=sum(bool(p['counts']['labPapers']) for p in new),
        labs_without_papers=[p['pi'] for p in new if not p['counts']['labPapers']],years={y:sum(r['year']==y for r in b) for y in range(2016,2027)})
    assert all(result['years'].values()),'Every requested year must be represented'
    (OUT/'trial-preservation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
