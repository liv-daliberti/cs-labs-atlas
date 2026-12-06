"""Check the final isolated native package against the untouched canonical baseline."""
import gzip
import hashlib
import json
import os
import subprocess
from pathlib import Path

import atlas_paths as P

OUT=Path(os.environ['TAU_REPORT'])


def read(path):
    return json.loads(Path(path).read_text())


def papers(path):
    return [json.loads(line) for line in gzip.open(path,'rt') if line.strip()]


def main():
    baseline=read(OUT/'baseline-files.json')
    for name,entry in baseline.items():
        if name=='census-overrides-school.json':continue
        assert hashlib.sha256(Path(entry['path']).read_bytes()).hexdigest()==entry['sha256'],'Canonical input changed during isolated trial'
    original=read(baseline['pis.json']['path']);final=read(P.data('pis.json','tau'))
    assert len(final)==len(original)==108
    assert {p['pi'] for p in original}=={p['pi'] for p in final}
    old=papers(baseline['lab_papers.jsonl.gz']['path']);new=papers(P.data('lab_papers.jsonl.gz','tau'))
    key=lambda r:(r['pi'],r.get('oa'),r.get('work'))
    assert {key(r) for r in old}<={key(r) for r in new}
    assert read(baseline['students.json']['path'])==read(P.data('students.json','tau'))
    assert papers(baseline['student_papers.jsonl.gz']['path'])==papers(P.data('student_papers.jsonl.gz','tau'))
    subprocess.run([str(P.PY),str(P.TOOLS/'validate.py'),'tau','--json',str(OUT/'trial-validation.json')],check=True)
    bindings=read(P.data('identity-bindings-school.json','tau'))
    assert 'https://openalex.org/A5018113933' in bindings['Gil Cohen']['mixed_openalex']
    P.reviewed_path('identity-bindings-school.json','tau',code=OUT.parents[2]).write_text(json.dumps(bindings,indent=1,ensure_ascii=False)+'\n')
    result=dict(school='tau',canonical_inputs_unchanged=True,faculty_preserved=len(final),original_paper_links_preserved=len(old),
                all_students_and_links_preserved=True,pi_paper_links=len(new),labs_with_papers=sum(bool(p['counts']['labPapers']) for p in final),
                labs_without_papers=[p['pi'] for p in final if not p['counts']['labPapers']],
                new_work_ids=[r.get('oa') for r in new if (r.get('oa') or '').rsplit('/',1)[-1] in {p['work'].rsplit('/',1)[-1] for p in read(OUT/'late-proposals.json')['proposals']}])
    if (OUT/'trial-preservation.json').exists() and not (OUT/'trial-preservation-2026-only.json').exists():
        (OUT/'trial-preservation-2026-only.json').write_bytes((OUT/'trial-preservation.json').read_bytes())
    result['years']={y:sum(r['year']==y for r in new) for y in range(2016,2027)}
    assert all(result['years'].values()),'Full-window recovery must include every requested year'
    (OUT/'trial-preservation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
