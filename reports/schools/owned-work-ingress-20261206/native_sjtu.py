"""Rebuild SJTU privately with the reviewed byline fix and unchanged raw inputs."""
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O
import school_closeout as C

key = 'sjtu'
out = P.SCRATCH / 'first40-stage05-20261203/sjtu-owned-ingress-1207'
out.mkdir(exist_ok=True)
assert not (out / 'input-seal.json').exists()
source = Path(os.environ['CS_ATLAS_TOOLS']).parent
specs = C.input_specs(key)
def state():
    return {p: C.fingerprint(p, s['content']) for p, s in specs.items()}
before = state()
package = ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json']
baseline_hashes = {n: C.fingerprint(P.data(n, key)) for n in package}
overlay = out / 'overlay'
O.build(key, overlay, worktree=source, main=P.CODE, private=True, layout='school')
for folder in {O.out_part(overlay, key, 'reviewed', layout='school'), P.data('census-overrides.json', root=overlay).parent}:
    frozen = folder.with_name(folder.name + '-frozen')
    shutil.copytree(folder, frozen, symlinks=False)
    shutil.rmtree(folder)
    frozen.rename(folder)
reviewed = {}
for name in ['identity-bindings-school.json', 'pi-publication-lists.json', 'faculty-periods.json', 'census-overrides-school.json', 'audit-identity.json']:
    branch = P.data(name, key, root=source, layout='split')
    assert branch.read_bytes() == P.data(name, key).read_bytes(), ('Scientific source differs from canonical', name)
    target = O.out_part(overlay, key, 'reviewed', layout='school') / name
    shutil.copy2(branch, target)
    reviewed[name] = hashlib.sha256(branch.read_bytes()).hexdigest()
assert state() == before
seal = dict(school=key, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], overlay=str(overlay),
            canonical_inputs=before, baseline_package=baseline_hashes, reviewed_source_hashes=reviewed,
            raw_input_changes=[], notice='Private current-code experiment only; no source decisions or canonical package changes.')
(out / 'input-seal.json').write_text(json.dumps(seal, indent=2) + '\n')
def load(path):
    if str(path).endswith('.gz'):
        with gzip.open(path, 'rt') as handle:
            return [json.loads(line) for line in handle if line.strip()]
    return json.loads(path.read_text())
old_pis = load(P.data('pis.json', key))
old_students = load(P.data('students.json', key))
old_papers = load(P.data('lab_papers.jsonl.gz', key))
old_links = load(P.data('student_papers.jsonl.gz', key))
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'))
subprocess.run([sys.executable, '-u', str(source / 'tools/pi_hierarchy.py'), key], env=env, check=True)
derived = O.out_part(overlay, key, 'derived', layout='school')
new_pis = load(derived / 'pis.json')
new_students = load(derived / 'students.json')
new_papers = load(derived / 'lab_papers.jsonl.gz')
new_links = load(derived / 'student_papers.jsonl.gz')
def ids(row):
    return {(k, str(row[k]).lower() if k == 'doi' else row[k]) for k in ['oa', 'work', 'doi'] if row.get(k)}
def missing_claims(old, new, student=False):
    claims = {}
    for row in new:
        owner = (row['pi'], row.get('student')) if student else row['pi']
        bucket = claims.setdefault(owner, set())
        for edition in [row] + (row.get('editions') or []):
            bucket.update(ids(edition))
    return [r for r in old if not ids(r) & claims.get((r['pi'], r.get('student')) if student else r['pi'], set())]
def memberships(value):
    return {(pi, json.dumps(row, sort_keys=True)) for pi, rows in value.items() for row in rows}
new_by = {p['pi']: p for p in new_pis}
protected = ['personIds', 'rank', 'title', 'departments', 'piBasis', 'lab', 'periods', 'listings', 'listingsAfterMove', 'mergedCensusRows']
changes = [dict(pi=p['pi'], field=f) for p in old_pis for f in protected if p.get(f) != new_by.get(p['pi'], {}).get(f)]
anchors_lost = [dict(pi=p['pi'], field=f, values=sorted(set(p.get(f) or []) - set(new_by.get(p['pi'], {}).get(f) or []))) for p in old_pis for f in ['names', 'dblp', 'orcid'] if set(p.get(f) or []) - set(new_by.get(p['pi'], {}).get(f) or [])]
new_orcids = [dict(pi=p['pi'], added=sorted(set(p.get('orcid') or []) - set(next((o for o in old_pis if o['pi'] == p['pi']), {}).get('orcid') or []))) for p in new_pis if set(p.get('orcid') or []) - set(next((o for o in old_pis if o['pi'] == p['pi']), {}).get('orcid') or [])]
preservation = dict(pi_counts=[len(old_pis), len(new_pis)], memberships=[len(memberships(old_students)), len(memberships(new_students))],
                    missing_memberships=sorted(memberships(old_students) - memberships(new_students)),
                    protected_pi_changes=changes, prior_anchor_losses=anchors_lost, unreviewed_new_orcids=new_orcids,
                    paper_claim_counts=[len(old_papers), len(new_papers)], student_link_counts=[len(old_links), len(new_links)],
                    missing_paper_claims=missing_claims(old_papers, new_papers), missing_student_links=missing_claims(old_links, new_links, True),
                    notice='All differences are explicit review items; no automatic source/genre/date waiver or promotion approval.')
(out / 'preservation.json').write_text(json.dumps(preservation, ensure_ascii=False, indent=2) + '\n')
check = "import json,sys;from pathlib import Path;import stage_gate as G;g={str(i):G.evaluate('sjtu',str(i)) for i in range(6)};Path(sys.argv[1]).write_text(json.dumps(dict(school='sjtu',gates=g),ensure_ascii=False,indent=2)+'\\n')"
subprocess.run([sys.executable, '-c', check, str(out / 'gates.json')], env=env, check=True)
after = state()
changed = [p for p in before if before[p] != after[p]]
receipt = dict(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), canonical_unchanged=not changed,
               changed_inputs=changed, canonical_package_unchanged=baseline_hashes == {n: C.fingerprint(P.data(n, key)) for n in package},
               outputs={n: C.fingerprint(derived / n) for n in package})
(out / 'output-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
assert not changed and receipt['canonical_package_unchanged']
print('PRIVATE_SJTU_EXPERIMENT_COMPLETE', flush=True)
