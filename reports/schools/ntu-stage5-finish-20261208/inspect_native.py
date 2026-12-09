"""Independently measure exact native NTU conservation and live gates."""
import gzip
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
import runpy
import re
import shutil
import subprocess
import sys

import atlas_paths as P

ROOT = P.SCRATCH / 'ntu-stage5-finish-20261208'
ATTEMPT = os.environ.get('NTU_STAGE5_ATTEMPT','native-04')
assert re.fullmatch(r'native-\d{2}',ATTEMPT)
OUT = ROOT / ATTEMPT
INSPECTION_TAG = os.environ.get('NTU_STAGE5_INSPECTION_TAG')
if INSPECTION_TAG:
    assert re.fullmatch(r'inspection-\d{2}', INSPECTION_TAG) and int(INSPECTION_TAG[-2:]) >= 2
RESULTS = OUT / INSPECTION_TAG if INSPECTION_TAG else OUT
ALIAS_PROPOSAL_SHA256 = 'ba3265639bf64273a38b3c7434ee5fe6a1a1bb97037b7ab5626b56150f242b29'
ALIAS_REVIEW_SHA256 = '79d92e8927d7b9ca2e63a4ac4084de9d5b63f2273b9a41f49862c5dda14ca327'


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


def student_rows(rows):
    return Counter((pi, json.dumps(row, sort_keys=True, separators=(',', ':'), ensure_ascii=False))
                   for pi, values in rows.items() for row in values)


def validate_additive_names(before, after, cases):
    """Permit exactly the signed spelling additions; retain every other PI field."""
    fields = ['personIds', 'lab', 'mergedCensusRows', 'rank', 'title', 'departments']
    assert set(before) == set(after)
    changed = {name for name in before if before[name].get('names') != after[name].get('names')}
    approved = {case['pi']: case for case in cases}
    assert len(approved) == len(cases) == 11 and changed == set(approved)
    for name in before:
        assert all(before[name].get(field) == after[name].get(field) for field in fields)
    for name, case in approved.items():
        assert before[name]['names'] == case['before_names'] and after[name]['names'] == case['after_names']
        assert not (set(before[name]['names']) - set(after[name]['names']))
        assert sorted(set(after[name]['names']) - set(before[name]['names'])) == case['added_aliases']
        assert not case['removed_aliases']
        assert set(case['added_aliases']) <= set(case['exact_reviewed_binding_aliases'])
    assert sum(len(case['added_aliases']) for case in cases) == 14
    return {name: approved[name]['added_aliases'] for name in sorted(approved)}


def reviewed_aliases(before, after, seal, receipt, paths):
    here = Path(__file__).parent
    proposal_path = here / 'native-receipts/native06-additive-aliases-proposal.json'
    review_path = here / 'independent-reviews/native06-additive-aliases.json'
    assert digest(proposal_path) == ALIAS_PROPOSAL_SHA256
    assert ALIAS_REVIEW_SHA256 and digest(review_path) == ALIAS_REVIEW_SHA256
    proposal, review = read(proposal_path), read(review_path)
    assert review['decision'].startswith('PASS') and review['proposal']['sha256'] == ALIAS_PROPOSAL_SHA256
    assert proposal['native_job'] == receipt['job_id'] and proposal['native_receipt_sha256'] == digest(OUT / 'output-receipt.json')
    assert proposal['input_seal_sha256'] == digest(OUT / 'input-seal.json')
    assert proposal['baseline_pis_sha256'] == digest(seal['baseline']['pis.json']['path'])
    assert proposal['native_pis_sha256'] == digest(paths['pis.json'])
    source_review = here / 'independent-reviews/new29-source-review.json'
    assert digest(source_review) == proposal['source_review']['sha256'] == '70776b0ed19f65dddae8c7affeb1c6b548ef4a39be6ee411fea803679ae4784b'
    signed = {case['pi']: case for case in read(source_review)['cases']}
    bindings = read(P.reviewed_path('identity-bindings-school.json', 'ntu', Path(seal['overlay'])))
    for case in proposal['cases']:
        binding = bindings[case['pi']]
        actual = hashlib.sha256(json.dumps(binding, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
        assert actual == case['binding_sha256_canonical_json'] == signed[case['pi']]['binding_sha256_canonical_json']
        assert binding.get('aliases', []) == case['exact_reviewed_binding_aliases']
    additions = validate_additive_names(before, after, proposal['cases'])
    return dict(proposal_sha256=ALIAS_PROPOSAL_SHA256, independent_review_sha256=ALIAS_REVIEW_SHA256,
                additions=additions, exact_added_count=14, all_prior_aliases_preserved=True)


def links(rows):
    return {(row['pi'], row.get('student'), work_id(row), row.get('status'), row.get('basis')) for row in rows}


def main():
    job = os.environ['NTU_STAGE5_BUILD_JOB']
    account = subprocess.run(['sacct', '-j', job, '--noheader', '--parsable2', '--format=JobIDRaw,State,ExitCode'], check=True, capture_output=True, text=True)
    terminal = [line.split('|')[:3] for line in account.stdout.splitlines() if line.split('|')[0] == job]
    assert terminal == [[job, 'COMPLETED', '0:0']], terminal
    seal = read(OUT / 'input-seal.json')
    receipt = read(OUT / 'output-receipt.json')
    if ATTEMPT=='native-04' and 'job_id' not in receipt:
        assert job=='32790948', 'Only the known legacy producer may omit its job field'
    else:
        assert receipt['job_id']==job and receipt['attempt']==ATTEMPT
    assert receipt['ordinary_native_build'] and receipt['canonical_inputs_unchanged']
    if INSPECTION_TAG:
        RESULTS.mkdir(exist_ok=False)
        assert os.environ['SLURM_JOB_ID'] != job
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
    alias_review = reviewed_aliases(before_pi, after_pi, seal, receipt, paths) if INSPECTION_TAG else None
    old_student_rows, new_student_rows = student_rows(old['students.json']), student_rows(new['students.json'])
    student_equal = old_student_rows == new_student_rows
    if INSPECTION_TAG:
        student_equal = student_equal and sum(old_student_rows.values()) == sum(new_student_rows.values()) == 1951
    conservation = dict(pis=dict(before=len(before_pi),after=len(after_pi),removed=sorted(before_pi.keys()-after_pi.keys()),added=sorted(after_pi.keys()-before_pi.keys())),
        memberships=dict(before=len(memberships(old['students.json'])),after=len(memberships(new['students.json'])),removed=sorted(memberships(old['students.json'])-memberships(new['students.json']))),
        paper_relationships=dict(before=len(old_papers),after=len(new_papers),direct_missing=sorted(old_papers-new_papers),unexplained=sorted(old_papers-editions)),
        student_links=dict(before=len(links(old['student_papers.jsonl.gz'])),after=len(new_links),unexplained=sorted(links(old['student_papers.jsonl.gz'])-expanded)),
        stable_pi_identity_fields=id_fields,changed_stable_pi_identity_fields=changed_identity,
        byte_identical_students=digest(seal['baseline']['students.json']['path'])==digest(paths['students.json']),
        exact_student_row_multiset=dict(equal=student_equal, before_rows=sum(old_student_rows.values()), after_rows=sum(new_student_rows.values()),
            missing_with_multiplicity=sum((old_student_rows-new_student_rows).values()), added_with_multiplicity=sum((new_student_rows-old_student_rows).values())),
        approved_additive_aliases=alias_review)
    unapproved_identity = {name:fields for name,fields in changed_identity.items()
                           if not (alias_review and fields == ['names'] and name in alias_review['additions'])}
    conservation['unapproved_stable_pi_identity_changes'] = unapproved_identity
    conserved = not (conservation['pis']['removed'] or conservation['pis']['added'] or conservation['memberships']['removed'] or conservation['paper_relationships']['unexplained'] or conservation['student_links']['unexplained'] or unapproved_identity) and student_equal
    conservation['all_prior_facts_preserved'] = conserved
    (RESULTS / 'conservation.json').write_text(json.dumps(conservation,ensure_ascii=False,indent=1)+'\n')
    facts = runpy.run_path(str(Path(__file__).parent.parent / 'seu-stage5-close-20261208/positive_facts.py'))['facts']
    baseline_facts = facts(OUT / 'baseline')
    candidate_facts = facts(paths['pis.json'].parent)
    positive = {key:dict(before=len(values), after=len(candidate_facts[key]), missing=sorted(values-candidate_facts[key]), added_count=len(candidate_facts[key]-values)) for key,values in baseline_facts.items()}
    exact_positive = not any(row['missing'] for row in positive.values())
    (RESULTS / 'positive-facts.json').write_text(json.dumps(positive,ensure_ascii=False,indent=1)+'\n')
    gong = after_pi['Gong Tiantian']
    gong_rows = [r for r in new['lab_papers.jsonl.gz'] if r['pi'] == 'Gong Tiantian']
    gong_check = dict(verifiedWorks=gong['counts'].get('verifiedWorks'), labPapers=gong['counts'].get('labPapers'), exact_rows=len(gong_rows))
    gong_zero = gong_check == dict(verifiedWorks=0, labPapers=0, exact_rows=0)
    overlay = Path(seal['overlay'])
    identity_audit=None
    if seal.get('identity_frame')=='final-identity-frame-v3':
        audit_path=P.reviewed_path('audit-identity.json','ntu',overlay)
        audit=read(audit_path)
        assert digest(audit_path)=='eb58bfc5758116e62c5fd6c797a08ea6242434e9a9f977ff390c96ab519b54b5'
        frame=read(ROOT/'final-identity-frame-v3/receipt.json')
        assert digest(ROOT/'final-identity-frame-v3/receipt.json')==seal['identity_frame_receipt_sha256']
        assert len(audit['population'])==frame['population']==58 and frame['mandatory']==42
        assert audit['n']==len(audit['sample'])==len(audit['verdicts'])==50
        assert audit['sample_hash']==frame['sample_hash']=='225848f4713482f0'
        assert audit['seed']=='ntu-identity-stage5-20261206'
        assert all(v['verdict']=='pass' for v in audit['verdicts']) and not audit.get('owner_independence_waiver')
        identity_audit=dict(population=58,mandatory=42,sample=50,sample_hash=audit['sample_hash'],seed=audit['seed'],reviewer=audit['reviewer'],sha256=digest(audit_path))
    env = dict(os.environ, CS_ATLAS_CODE=str(overlay),CS_ATLAS_WORK=str(overlay),CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'),CS_ATLAS_CENSUS=str(overlay/'census'),CS_ATLAS_LISTINGS=str(overlay/'listings'),CS_ATLAS_PERIODS=str(overlay/'periods'),CS_ATLAS_CAPTURES=str(overlay/'captures'),CS_ATLAS_SCHOOL_CONFIGS=str(overlay/'schools'))
    bootstrap = str(Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
    code = 'import runpy,sys,json;from pathlib import Path;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");import stage_gate as G;g={str(i):G.evaluate("ntu",str(i))for i in range(6)};Path(sys.argv[2]).write_text(json.dumps(g,ensure_ascii=False,indent=1)+"\\n");print(json.dumps({k:{x:v[x]for x in ["gate","open"]}for k,v in g.items()}))'
    subprocess.run([sys.executable,'-I','-u','-c',code,bootstrap,str(RESULTS/'gates.json')],env=env,check=True)
    gates = read(RESULTS/'gates.json')
    diagnostic = None
    if INSPECTION_TAG:
        diagnostic = ROOT / (ATTEMPT + '-' + INSPECTION_TAG + '-check.json')
        assert not diagnostic.exists()
        env['NTU_STAGE5_DIAGNOSTIC'] = INSPECTION_TAG
    check_code = 'import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");runpy.run_path(sys.argv[2],run_name="__main__")'
    subprocess.run([sys.executable,'-I','-u','-c',check_code,bootstrap,str(Path(__file__).with_name('check_new_claims.py'))],env=env,check=True)
    if diagnostic:
        with diagnostic.open('rb') as source, (RESULTS/'new-claims-check.json').open('xb') as target:
            shutil.copyfileobj(source, target)
        assert digest(diagnostic) == digest(RESULTS/'new-claims-check.json')
    result=dict(school='ntu',native_job=dict(job_id=job,state='COMPLETED',exit_code='0:0',accounting=account.stdout),canonical_source_producer=receipt['code_commit'],native_receipt_sha256=digest(OUT/'output-receipt.json'),conservation_sha256=digest(RESULTS/'conservation.json'),conservation_pass=conserved,exact_positive_facts_preserved=exact_positive,positive_facts_sha256=digest(RESULTS/'positive-facts.json'),gong=gong_check,gong_zero=gong_zero,strict_gates_0_to_5_pass=all(r['gate']=='pass' and r['open']==0 and not any(r.get(k) for k in ('waiver','items','unwaived_items','waived_items'))for r in gates.values()),gates_sha256=digest(RESULTS/'gates.json'),counts=dict(pis=len(after_pi),paper_relationships=len(new_papers),paper_labs=len({p['pi']for p in new['lab_papers.jsonl.gz']}),student_links=len(new_links)))
    result['new_claims_check_sha256'] = digest(RESULTS/'new-claims-check.json')
    result['new_claims_check_pass'] = read(RESULTS/'new-claims-check.json')['pass']
    result['independent_identity_audit']=identity_audit
    result.update(inspection_tag=INSPECTION_TAG, inspection_directory=str(RESULTS), inspection_job_id=os.environ['SLURM_JOB_ID'],
                  native_producer_commit=receipt['code_commit'], inspection_snapshot_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
                  inspection_helper_sha256=digest(Path(__file__)))
    if alias_review:
        result['finite_alias_approval'] = dict(
            repository_path='reports/schools/ntu-stage5-finish-20261208/independent-reviews/native06-additive-aliases.json',
            sha256=ALIAS_REVIEW_SHA256,
            proposal_repository_path='reports/schools/ntu-stage5-finish-20261208/native-receipts/native06-additive-aliases-proposal.json',
            proposal_sha256=ALIAS_PROPOSAL_SHA256, exact_added_count=14)
    if diagnostic:
        result['mechanical_claim_check_source'] = dict(path=str(diagnostic), sha256=digest(diagnostic))
    (RESULTS/'validation.json').write_text(json.dumps(result,indent=1)+'\n')
    print(json.dumps(result),flush=True)
    assert conserved, 'Prior scientific fact changes require individual explanation and approval; never silently project them away.'
    assert exact_positive, 'Exact positive facts require individual explanation and approval.'
    assert gong_zero, 'Gong yield changed: retire or rebind the independently reviewed zero-yield reason.'
    assert result['strict_gates_0_to_5_pass'], 'Native gate findings must be resolved before delivery.'


if __name__ == '__main__':
    main()
