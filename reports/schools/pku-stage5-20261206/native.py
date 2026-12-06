"""Diagnose refreshed PKU privately with exact admitted-fact preservation."""
import datetime as dt
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import atlas_paths as P
import overlay_root as O
import school_closeout as C

KEY = 'pku'
ROOT = P.SCRATCH / 'stage5-pku-20261206'
OVERLAY = ROOT / os.environ.get('ATLAS_PKU_OVERLAY', 'protocol-refresh/overlay')
OUT = ROOT / os.environ.get('ATLAS_PKU_NATIVE_RUN', 'native-stock-diagnostic')
OUT.mkdir(exist_ok=True)
assert not (OUT / 'input-seal.json').exists()
SPECS = C.input_specs(KEY)


def state():
    return {p: C.fingerprint(p, s['content']) for p, s in SPECS.items()}


def read(path):
    if path.name.endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as stream:
            return [json.loads(line) for line in stream]
    return json.loads(path.read_text())


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def facts(folder):
    pis = read(folder / 'pis.json')
    students = read(folder / 'students.json')
    papers = read(folder / 'lab_papers.jsonl.gz')
    return {
        'pis': {r['pi'] for r in pis},
        'pi_role_window_facts': {encoded({k: r.get(k) for k in ('pi', 'personIds', 'rank', 'title', 'departments', 'piBasis', 'lab', 'periods', 'listings', 'listingsAfterMove')}) for r in pis},
        'pi_names': {encoded(dict(pi=r['pi'], name=n)) for r in pis for n in r.get('names') or []},
        'pi_anchors': {encoded(dict(pi=r['pi'], kind=k, identifier=v)) for r in pis for k in ('dblp', 'orcid', 'reviewedOpenAlex') for v in r.get(k) or []},
        'student_rows': {encoded(dict(pi=pi, **s)) for pi, members in students.items() for s in members},
        'lab_paper_claims': {encoded({k: r.get(k) for k in ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date')}) for r in papers},
        'lab_paper_edition_identifiers': {encoded(dict(pi=r['pi'], kind=k, identifier=e[k])) for r in papers for e in [r] + (r.get('editions') or []) for k in ('work', 'oa', 'doi') if e.get(k)},
        'student_paper_claims': {encoded(r) for r in read(folder / 'student_papers.jsonl.gz')},
    }


before = state()
admitted = facts(ROOT / 'admitted')
private_env = dict(os.environ, CS_ATLAS_CODE=str(OVERLAY), CS_ATLAS_WORK=str(OVERLAY),
                   CS_ATLAS_HIERARCHY=str(OVERLAY / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(OVERLAY / 'school-data'),
                   CS_ATLAS_CENSUS=str(OVERLAY / 'census'), CS_ATLAS_LISTINGS=str(OVERLAY / 'listings'),
                   CS_ATLAS_PERIODS=str(OVERLAY / 'periods'), CS_ATLAS_CAPTURES=str(OVERLAY / 'captures'))
seal = dict(school=KEY, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before,
            overlay=str(OVERLAY), started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
            admitted_fact_counts={k: len(v) for k, v in admitted.items()},
            status='Private diagnostic only: weak stock proposals and final independent audit remain pending')
(OUT / 'input-seal.json').write_text(json.dumps(seal, indent=2) + '\n')
subprocess.run([sys.executable, '-u', str(Path(os.environ['CS_ATLAS_TOOLS']) / 'pi_hierarchy.py'), KEY], env=private_env, check=True)
check = """import json,sys;from pathlib import Path;import stage_gate as G;g={str(i):G.evaluate('pku',str(i)) for i in range(6)};(Path(sys.argv[1])/'gates.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\\n');print('PRIVATE_PKU_GATES',{k:len(v['items']) for k,v in g.items()},flush=True)"""
subprocess.run([sys.executable, '-c', check, str(OUT)], env=private_env, check=True)
candidate = facts(O.out_part(OVERLAY, KEY, 'derived', layout=O.layout_of()))
comparison = {k: dict(before=len(admitted[k]), after=len(candidate[k]), missing=sorted(admitted[k] - candidate[k]), added=sorted(candidate[k] - admitted[k])) for k in admitted}
after = state()
changed = [p for p in before if before[p] != after[p]]
receipt = dict(school=KEY, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_unchanged=not changed,
               changed_canonical_inputs=changed, preservation=comparison,
               all_admitted_facts_preserved=not any(v['missing'] for v in comparison.values()),
               finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
(OUT / 'preservation.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
assert not changed, changed
assert receipt['all_admitted_facts_preserved'], 'Inspect exact missing facts before considering candidate'
package = OUT / 'package'
package.mkdir()
for name in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json'):
    shutil.copy2(O.out_part(OVERLAY, KEY, 'derived', layout=O.layout_of()) / name, package / name)
print('PKU_PRIVATE_NATIVE_FINISHED', {k: (v['before'], v['after']) for k, v in comparison.items()}, flush=True)
