"""Verify a released school's repaired candidate with the ordinary native tools.

The onboarding-only closeout CLI does not accept released schools. This runner
preserves WashU's charter status and runs its existing build/copy/diagnosis
commands in the approved private overlay. It draws no audits and installs nothing.
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess


def read(path):
    path = Path(path)
    if path.name.endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as stream:
            return [json.loads(line) for line in stream if line.strip()]
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation', type=Path, required=True)
    parser.add_argument('--private-root', type=Path,
                        help='Explicit candidate root under project scratch, matching preparation')
    args = parser.parse_args()
    prepared = args.preparation.resolve()
    doc = read(prepared)
    if not os.environ.get('SLURM_JOB_ID') or not doc.get('private_only') or not doc.get('canonical_unchanged'):
        raise ValueError('A completed private preparation and compute job are required')
    view = Path(doc['view']).resolve()
    if prepared.parent not in view.parents or doc['school'] != 'washu':
        raise ValueError('Unexpected school or escaped private view')
    for ref in [doc['plan'], doc['review'], *doc['reviewed_outputs'].values()]:
        if sha(ref['path']) != ref['sha256']:
            raise ValueError('Changed approved preparation input: ' + ref['path'])
    for path, expected in doc['verified_source_files'].items():
        if sha(path) != expected:
            raise ValueError('Changed reviewed original: ' + path)
    tools = Path(os.environ['CS_ATLAS_TOOLS']).resolve()
    os.environ.update(CS_ATLAS_CODE=str(view), CS_ATLAS_WORK=str(view),
        CS_ATLAS_HIERARCHY=str(view / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(view / 'school-data'),
        CS_ATLAS_CENSUS=str(view / 'census'), CS_ATLAS_LISTINGS=str(view / 'listings'),
        CS_ATLAS_PERIODS=str(view / 'periods'), CS_ATLAS_CAPTURES=str(view / 'captures'),
        CS_ATLAS_EVIDENCE_DIR=doc['evidence_dir'], CS_ATLAS_SCHOOL_CONFIGS=str(tools.parent / 'schools'))
    runpy.run_path(str(tools / 'school_web.py'), run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    import overlay_root as O
    import school_closeout as C
    import stage_gate as G
    from pihier import preflight

    allowed = (args.private_root or P.SCRATCH / 'og40-gap-source-20261211/washu/private-native').resolve()
    if P.SCRATCH.resolve() not in allowed.parents:
        raise ValueError('Private candidate root must remain under project scratch')
    if allowed.resolve() not in prepared.parents:
        raise ValueError('Preparation is outside the claimed private task directory')
    output = prepared.parent / ('native-' + os.environ['SLURM_JOB_ID'])
    output.mkdir()
    preflight.check('washu')
    original_plan = read(doc['plan']['path'])
    specs = C.input_specs('washu')
    specs[str(prepared)] = dict(content=True)
    for path in doc['verified_source_files']:
        specs[path] = dict(content=True)
    for ref in [doc['plan'], doc['review']]:
        specs[ref['path']] = dict(content=True)
    seal = dict(school='washu', code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
                source_preparation_commit=doc['code_commit'], view=str(view),
                inputs={p: dict(s, fingerprint=C.fingerprint(p, s['content'])) for p, s in specs.items()})
    C.write(output / 'input-seal.json', seal)

    def unchanged():
        changed = C.changed_inputs(seal)
        if changed or O.verify(view, 'washu'):
            raise ValueError('Sealed inputs or canonical native outputs changed: ' + repr(changed))
        if any(sha(p) != h for p, h in original_plan['preimages'].items()):
            raise ValueError('Canonical scientific reviewed inputs changed')
    unchanged()
    sources = C.source_preflight('washu')
    if any(g['gate'] != 'pass' for g in sources.values()):
        C.write(output / 'source-preflight.json', sources)
        raise ValueError('Stock source prerequisites must pass before native build')
    artifacts = {}
    for name, argv in C.phases('washu'):
        unchanged()
        print('PHASE', name, flush=True)
        with (output / (name + '.log')).open('x') as log:
            subprocess.run(argv, check=True, stdout=log, stderr=subprocess.STDOUT, cwd=view)
        unchanged()
        artifacts.update(C.capture_outputs('washu', name))
        C.write(output / 'native-output-manifest.json', artifacts)
    report = read(P.data('report.json', 'washu'))
    code = report['provenance']['code']
    if code['commit'] != seal['code_commit'] or not code.get('snapshot') or code.get('dirty'):
        raise ValueError('Native producer provenance does not match the clean pinned snapshot')
    gates = {str(i): G.evaluate('washu', str(i)) for i in range(6)}
    before = read(prepared.parent / 'admitted/lab_papers.jsonl.gz')
    after = read(P.data('lab_papers.jsonl.gz', 'washu'))
    fields = ('pi', 'work', 'oa', 'doi', 'title', 'year', 'date')
    def atoms(rows):
        return collections.Counter(json.dumps({k: r.get(k) for k in fields}, sort_keys=True) for r in rows)
    missing = list((atoms(before) - atoms(after)).elements())
    old_pis = read(prepared.parent / 'admitted/pis.json')
    new_pis = read(P.data('pis.json', 'washu'))
    students_equal = read(prepared.parent / 'admitted/students.json') == read(P.data('students.json', 'washu'))
    people_equal = sorted(p['pi'] for p in old_pis) == sorted(p['pi'] for p in new_pis)
    unchanged()
    result = dict(school='washu', code_commit=seal['code_commit'], private_only=True,
        canonical_unchanged=True, native_verified=True, audits_drawn=False, gates=gates,
        counts=dict(pis_before=len(old_pis), pis_after=len(new_pis),
                    paper_claims_before=len(before), paper_claims_after=len(after)),
        complete_prior_student_rows_unchanged=students_equal, pi_population_unchanged=people_equal,
        missing_prior_paper_atoms=[json.loads(s) for s in missing],
        verdict='pass' if students_equal and people_equal and not missing
                and all(g['gate'] == 'pass' for g in gates.values()) else 'fail',
        limits='Private native and exhaustive conservation measurement only; independent final acceptance and integration remain separate.')
    C.write(output / 'output-receipt.json', result)
    print(json.dumps(result), flush=True)
    if result['verdict'] != 'pass':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
