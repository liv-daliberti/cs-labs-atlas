"""Independently measure exact native NTU conservation and live gates."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import atlas_paths as P

ROOT = P.SCRATCH / 'ntu-stage5-finish-20261208'
OUT = ROOT / 'native-04'


def read(path):
    path = Path(path)
    if str(path).endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as handle:
            return [json.loads(line) for line in handle if line.strip()]
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def work_id(row):
    return row.get('oa') or row.get('work') or row.get('doi') or row.get('title')


def semantic_papers(rows):
    return {(row['pi'], work_id(row)) for row in rows}


def memberships(rows):
    return {(pi, json.dumps(row, sort_keys=True, ensure_ascii=False)) for pi, values in rows.items() for row in values}


def links(rows):
    return {(row['pi'], row.get('student'), work_id(row), row.get('status'), row.get('basis')) for row in rows}


def main():
    seal = read(OUT / 'input-seal.json')
    receipt = read(OUT / 'output-receipt.json')
    assert receipt['ordinary_native_build'] and receipt['canonical_inputs_unchanged']
    assert digest(OUT / 'input-seal.json') == receipt['input_seal_sha256']
    paths = {name: Path(ref['path']) for name, ref in receipt['outputs'].items()}
    for name, path in paths.items():
        assert digest(path) == receipt['outputs'][name]['sha256']
    old = {}
    new = {}
    for name, ref in seal['baseline'].items():
        assert digest(ref['path']) == ref['sha256']
        old[name] = read(ref['path'])
        new[name] = read(paths[name])
    before_pi = {p['pi']:p for p in old['pis.json']}
    after_pi = {p['pi']:p for p in new['pis.json']}
    assert len(before_pi) == len(old['pis.json']) and len(after_pi) == len(new['pis.json'])
    old_papers = semantic_papers(old['lab_papers.jsonl.gz'])
    new_papers = semantic_papers(new['lab_papers.jsonl.gz'])
    editions = {(row['pi'], identifier) for row in new['lab_papers.jsonl.gz']
                for identifier in [work_id(row), *(work_id(e) for e in row.get('editions', []))] if identifier}
    aliases = {}
    for row in new['lab_papers.jsonl.gz']:
        aliases[(row['pi'], work_id(row))] = {work_id(row), *(work_id(e) for e in row.get('editions', []))}
    new_links = links(new['student_papers.jsonl.gz'])
    expanded = {(pi, student, alias, status, basis) for pi, student, wid, status, basis in new_links
                for alias in aliases.get((pi, wid), {wid}) if alias}
    id_fields = ['personIds', 'lab', 'mergedCensusRows', 'names', 'rank', 'title', 'departments']
    changed_identity = {name:[field for field in id_fields if before_pi[name].get(field) != after_pi[name].get(field)]
                        for name in before_pi.keys() & after_pi.keys()}
    changed_identity = {name:fields for name, fields in changed_identity.items() if fields}
    conservation = dict(pis=dict(before=len(before_pi),after=len(after_pi),removed=sorted(before_pi.keys()-after_pi.keys()),added=sorted(after_pi.keys()-before_pi.keys())),
        memberships=dict(before=len(memberships(old['students.json'])),after=len(memberships(new['students.json'])),removed=sorted(memberships(old['students.json'])-memberships(new['students.json']))),
        paper_relationships=dict(before=len(old_papers),after=len(new_papers),direct_missing=sorted(old_papers-new_papers),unexplained=sorted(old_papers-editions)),
        student_links=dict(before=len(links(old['student_papers.jsonl.gz'])),after=len(new_links),unexplained=sorted(links(old['student_papers.jsonl.gz'])-expanded)),
        stable_pi_identity_fields=id_fields,changed_stable_pi_identity_fields=changed_identity,
        byte_identical_students=digest(seal['baseline']['students.json']['path'])==digest(paths['students.json']))
    conserved = not (conservation['pis']['removed'] or conservation['pis']['added'] or conservation['memberships']['removed'] or conservation['paper_relationships']['unexplained'] or conservation['student_links']['unexplained'] or changed_identity)
    conservation['all_prior_facts_preserved'] = conserved
    (OUT / 'conservation.json').write_text(json.dumps(conservation,ensure_ascii=False,indent=1)+'\n')
    overlay = Path(seal['overlay'])
    env = dict(os.environ, CS_ATLAS_CODE=str(overlay),CS_ATLAS_WORK=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_CENSUS=str(overlay/'census'),CS_ATLAS_LISTINGS=str(overlay/'listings'),CS_ATLAS_PERIODS=str(overlay/'periods'),CS_ATLAS_CAPTURES=str(overlay/'captures'),CS_ATLAS_SCHOOL_CONFIGS=str(overlay/'schools'))
    bootstrap = str(Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
    code = 'import runpy,sys,json;from pathlib import Path;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");import stage_gate as G;g={str(i):G.evaluate("ntu",str(i))for i in range(6)};Path(sys.argv[2]).write_text(json.dumps(g,ensure_ascii=False,indent=1)+"\\n");print(json.dumps({k:{x:v[x]for x in ["gate","open"]}for k,v in g.items()}))'
    subprocess.run([sys.executable,'-I','-u','-c',code,bootstrap,str(OUT/'gates.json')],env=env,check=True)
    gates = read(OUT/'gates.json')
    result=dict(canonical_source_producer=receipt['code_commit'],native_receipt_sha256=digest(OUT/'output-receipt.json'),conservation_sha256=digest(OUT/'conservation.json'),conservation_pass=conserved,strict_gates_0_to_5_pass=all(r['gate']=='pass' and r['open']==0 and not r.get('waiver')for r in gates.values()),gates_sha256=digest(OUT/'gates.json'),counts=dict(pis=len(after_pi),paper_relationships=len(new_papers),paper_labs=len({p['pi']for p in new['lab_papers.jsonl.gz']}),student_links=len(new_links)))
    (OUT/'validation.json').write_text(json.dumps(result,indent=1)+'\n')
    print(json.dumps(result),flush=True)
    assert conserved, 'Prior scientific fact changes require individual explanation and approval; never silently project them away.'
    assert result['strict_gates_0_to_5_pass'], 'Native gate findings must be resolved before delivery.'


if __name__ == '__main__':
    main()
