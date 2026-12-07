"""Verify all original USC faculty IDs, links, student records and requested years."""
import collections
import gzip
import hashlib
import json
import os
import subprocess
from pathlib import Path
import atlas_paths as P
OUT=Path(os.environ['USC_REPORT'])
def read(p):return json.loads(Path(p).read_text())
def papers(p):return [json.loads(l)for l in gzip.open(p,'rt')if l.strip()]
def normalize_students(d,mapping):
    out=collections.defaultdict(list)
    for n,rows in d.items():out[mapping.get(n,n)].extend(rows)
    return dict(out)
def main():
    baseline=read(OUT/'baseline-files.json')
    for name,e in baseline.items():assert hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256'],('Canonical baseline changed',name)
    mapping=read(OUT/'faculty-entry-map.json')['canonical_for'];old=read(OUT/'native-before/pis.json');new=read(P.data('pis.json','usc'))
    assert len(old)==183 and len(new)==179
    assert {p['pi']for p in new}==set(mapping.values()),'All original faculty source entries must be represented'
    assert {i for p in old for i in p['personIds']}|set(read(OUT/'faculty-entry-map.json').get('additional_existing_collection_ids_preserved',[]))=={i for p in new for i in p['personIds']},'Every issued person ID must remain'
    a=papers(OUT/'native-before/lab_papers.jsonl.gz');b=papers(P.data('lab_papers.jsonl.gz','usc'));identifiers={(r['pi'],e.get('oa')or e.get('work'))for r in b for e in [r]+r.get('editions',[])}
    assert all((mapping[r['pi']],r.get('oa')or r.get('work'))in identifiers for r in a),'Every original paper association must remain native or as an explicit retained edition'
    first=OUT/'first-passing-trial/lab_papers.jsonl.gz'
    if first.exists():assert all((r['pi'],r.get('oa')or r.get('work'))in identifiers for r in papers(first)),'A prior passing-trial link disappeared without a native record or retained edition'
    assert normalize_students(read(OUT/'native-before/students.json'),mapping)==read(P.data('students.json','usc')),'Original student lists must be preserved across reviewed duplicate labels'
    before=papers(OUT/'native-before/student_papers.jsonl.gz');after=papers(P.data('student_papers.jsonl.gz','usc'))
    for r in before:r['pi']=mapping[r['pi']]
    assert before==after,'All original student-paper links preserved'
    subprocess.run([str(P.PY),str(P.TOOLS/'validate.py'),'usc','--json',str(OUT/'trial-validation.json')],check=True)
    result=dict(school='usc',original_faculty_source_entries=len(old),unique_faculty=len(new),all_original_person_ids_preserved=True,original_paper_links_preserved=len(a),all_students_and_links_preserved=True,canonical_inputs_unchanged=True,pi_paper_links=len(b),distinct_native_work_ids=len({r.get('oa')or r.get('work')for r in b}),labs_with_papers=sum(bool(p['counts']['labPapers'])for p in new),labs_without_papers=[p['pi']for p in new if not p['counts']['labPapers']],years={y:sum(r['year']==y for r in b)for y in range(2016,2027)})
    assert all(result['years'].values());(OUT/'trial-preservation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
