"""Test three finite citation drafts in a private UESTC native, never promote."""
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys


source = Path(os.environ['CS_ATLAS_TOOLS']).parent
runpy.run_path(str(source / 'tools/school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import overlay_root as O
import school_closeout as C


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


key = 'uestc'
draft = P.SCRATCH / 'mi-uestc-delivery-20261211/uestc/finite-citation-proposal-v1.json'
assert sha(draft) == '53fb59cefa509a18212f943b6254ef43bf6f8e13ff98aef2e696f888d0ab3419'
proposal = read(draft)
assert proposal['status'] == 'draft_pending_independent_source_review'
out = P.SCRATCH / 'mi-uestc-delivery-20261211/uestc' / ('native-finite-' + os.environ['SLURM_JOB_ID'])
out.mkdir(exist_ok=False)
overlay = out / 'overlay'
specs = C.input_specs(key)
for filename in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
                 'report.json', 'census-faculty.json'):
    specs[str(P.data(filename, key))] = dict(content=True)


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}


before = state()
O.build(key, overlay, worktree=source, private=True)
folder = O.out_part(overlay, key, 'reviewed', layout=O.layout_of())
frozen = folder.with_name(folder.name + '-frozen')
shutil.copytree(folder, frozen, symlinks=False)
shutil.rmtree(folder)
frozen.rename(folder)
changes = []
for filename in ('identity-bindings-school.json', 'pi-publication-lists.json', 'census-overrides-school.json'):
    path = P.reviewed_path(filename, key, code=overlay)
    assert overlay.resolve() in path.resolve().parents and not path.is_symlink()
    old = read(path) if path.exists() else {}
    new = copy.deepcopy(old)
    for case in proposal['cases']:
        person = case['person']
        if filename == 'identity-bindings-school.json':
            row = new.setdefault(person, {})
            assert not row.get('source_owned_publication_review'), 'Do not replace an existing scientific review'
            row.update(case['proposed_review'])
        elif filename == 'pi-publication-lists.json':
            row = new.setdefault(person, [])
            for work in case['proposed_credited_works']:
                citation = work['citation']
                if citation not in row:
                    row.append(citation)
        elif person == 'Ke Zhang':
            # The retained exact March2025 source proves a Professor point.
            # Research activity since2006 and the2010PhD are not appointment dates.
            evidence = dict(url=case['ownership']['url'], sha256=case['ownership']['sha256'],
                observed='2025-03-13', supported_role_year=2025, rank='ladder',
                quote=('Ke Zhang (张可) received the Ph.D. degree in computer system architecture from the '
                       'University of Electronic Science and Technology of China (UESTC), Chengdu, China, in 2010. '
                       'He is currently a Professor with the School of Computer Science and Engineering, UESTC.'),
                kind='exact_dated_owned_professor_profile')
            from bs4 import BeautifulSoup
            body = Path(case['ownership']['original'])
            assert sha(body) == evidence['sha256']
            text = ' '.join(BeautifulSoup(body.read_bytes(), 'html.parser').get_text(' ', strip=True).split())
            assert evidence['quote'] in text
            row = new.setdefault(person, {})
            row.setdefault('year_proofs', []).append(evidence)
            row['pi_basis'] = dict(kind='ladder_faculty',
                **{k: evidence[k] for k in ('url', 'sha256', 'quote', 'observed')},
                role='Professor with the School of Computer Science and Engineering, UESTC')
    changes.append(dict(file=filename, before=old, proposed=new))
    path.write_text(json.dumps(new, ensure_ascii=False, indent=2) + '\n')
write(out / 'proposed-inputs.json', dict(status='private_test_only_pending_independent_review',
    draft=dict(path=str(draft), sha256=sha(draft)), changes=changes))
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
    CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
    CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
    CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'),
    CS_ATLAS_SCHOOL_CONFIGS=str(source / 'schools'))
prefix = 'import runpy;runpy.run_path(' + repr(str(source / 'tools/school_web.py')) + ',run_name="trusted_school_web_bootstrap");'


def child(code, *args):
    subprocess.run([sys.executable, '-I', '-u', '-c', prefix + code, *map(str, args)], env=env, check=True)


child("from pathlib import Path;import atlas_paths as P,sys;r=Path(sys.argv[1]).resolve();assert all(r in P.data(n,'uestc').resolve().parents for n in ('pis.json','students.json','lab_papers.jsonl.gz','identity-bindings-school.json'));print('PRIVATE_ROUTES_VERIFIED')", overlay)
write(out / 'input-seal.json', dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
    canonical_inputs=before, draft_sha256=sha(draft), proposed_inputs_sha256=sha(out / 'proposed-inputs.json')))
for tool in ('census_build.py', 'pi_hierarchy.py'):
    child("import runpy,sys;sys.argv=[sys.argv[1],'uestc'];runpy.run_path(sys.argv[0],run_name='__main__')", source / 'tools' / tool)
child("import json,sys;from pathlib import Path;import stage_gate as G;g={str(i):G.evaluate('uestc',str(i))for i in range(6)};Path(sys.argv[1]).write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');print('GATES',{i:(v['gate'],len(v.get('unwaived_items',v.get('items',[]))))for i,v in g.items()})", out / 'gates.json')
assert state() == before, 'Canonical inputs changed during private replay'
write(out / 'receipt.json', dict(code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_unchanged=True,
    canonical_promotion_approved=False, independent_source_review_pending=True, output=str(out)))
print('PRIVATE_FINITE_CANDIDATE_COMPLETE', out, flush=True)
