"""Build a narrow NTU identity repair using unchanged ordinary native rules."""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sqlite3
import subprocess
import sys
import zlib

import atlas_paths as P
import overlay_root as O
import school_closeout as C

KEY = 'ntu'
ROOT = P.SCRATCH / 'ntu-stage5-finish-20261208'
ATTEMPT = os.environ.get('NTU_STAGE5_ATTEMPT', 'native-04')
assert re.fullmatch(r'native-\d{2}', ATTEMPT), 'Use a bounded named NTU native attempt'
OUT = ROOT / ATTEMPT
NAMES = ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json']


def read(path):
    path = Path(path)
    if str(path).endswith('.jsonl.gz'):
        with gzip.open(path, 'rt') as handle:
            return [json.loads(line) for line in handle if line.strip()]
    if str(path).endswith('.gz'):
        return json.loads(gzip.decompress(path.read_bytes()))
    return json.loads(path.read_text())


def sha(path):
    return C.fingerprint(path)['sha256']


def canonical_state():
    specs = C.input_specs(KEY)
    charter = str(P.SCHOOL_CONFIGS / 'ntu.toml')
    if charter in specs:
        specs[str(P.CODE / 'schools/ntu.toml')] = specs.pop(charter)
    return {str(path): dict(content=spec['content'], fingerprint=C.fingerprint(path, spec['content'])) for path, spec in specs.items()}


def prepare():
    OUT.mkdir(exist_ok=False)
    before = canonical_state()
    code = Path(os.environ['CS_ATLAS_TOOLS']).parent
    overlay = OUT / 'overlay'
    O.build(KEY, overlay, worktree=code, private=True)
    for folder in {O.out_part(overlay, KEY, 'reviewed', layout='school'), P.data('census-overrides.json', root=overlay).parent}:
        frozen = folder.with_name(folder.name + '-frozen')
        shutil.copytree(folder, frozen, symlinks=False)
        shutil.rmtree(folder)
        frozen.rename(folder)
    reviewed = O.out_part(overlay, KEY, 'reviewed', layout='school')
    for path in P.reviewed_path('', KEY, code).glob('*.json'):
        shutil.copy2(path, reviewed / path.name)
    charters = OUT / 'school-configs'
    shutil.copytree(code / 'schools', charters)
    (overlay / 'schools').unlink()
    (overlay / 'schools').symlink_to(charters)
    baseline = OUT / 'baseline'
    baseline.mkdir()
    baseline_refs = {}
    for name in NAMES:
        source = P.data(name, KEY)
        target = baseline / name
        shutil.copy2(source, target)
        assert sha(source) == sha(target)
        baseline_refs[name] = dict(path=str(target), sha256=sha(target))
    packet = read(code / 'reports/schools/ntu-stage5-finish-20261208/new29-source-packet.json')
    raw = O.out_part(overlay, KEY, 'raw', layout='school')
    store = raw / P.data('pi-works.sqlite', KEY).name
    assert not store.is_symlink()
    additions, variants, visited, retained_unselected = [], [], {}, []
    with sqlite3.connect(store) as db:
        db.execute('CREATE TABLE IF NOT EXISTS source_variants(store text,id text,compressed_sha256 text,body blob,primary key(store,id))')
        originals = dict(db.execute('SELECT id,body FROM works'))
        def retain(work, source):
            wid = work['id']
            assert isinstance(work.get('authorships'), list)
            scientific = dict(work)
            scientific.pop('relevance_score', None)  # Provider query rank is not native scientific metadata.
            observation = hashlib.sha256(json.dumps(scientific, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            if wid in visited:
                assert visited[wid] == observation, ('Conflicting reviewed scientific versions require adjudication', wid)
            visited[wid] = observation
            blob = zlib.compress(json.dumps(work, ensure_ascii=False).encode())
            old = db.execute('SELECT body FROM works WHERE id=?', (wid,)).fetchone()
            if old is None:
                db.execute('INSERT INTO works VALUES (?,?)', (wid, blob))
                additions.append(dict(work=wid, source=source, compressed_sha256=hashlib.sha256(blob).hexdigest()))
            elif json.loads(zlib.decompress(old[0])) != work:
                checksum = hashlib.sha256(blob).hexdigest()
                db.execute('INSERT OR IGNORE INTO source_variants VALUES (?,?,?,?)', ('ntu-stage5-reviewed-variant:' + checksum, wid, checksum, blob))
                variants.append(dict(work=wid, source=source, active_original_preserved=True, variant_compressed_sha256=checksum))
        for case in packet['cases']:
            expected = {(aid, wid) for aid, wids in case['binding']['openalex_work_scope'].items() for wid in wids}
            observed = set()
            for evidence in case['binding']['openalex_evidence']:
                source = Path(evidence['artifact'])
                assert sha(source) == evidence['sha256']
                work = read(source)
                assert work['id'] == evidence['work']
                pair = (evidence['author_id'], work['id'])
                if pair not in expected:
                    retained_unselected.append(dict(pi=case['pi'], pair=pair, artifact=evidence['artifact'], sha256=evidence['sha256'], disposition='Retained prior evidence outside the accepted exact scope; not materialized or granted.'))
                    continue
                assert any((author.get('author') or {}).get('id') == evidence['author_id'] for author in work['authorships'])
                observed.add(pair)
                retain(work, dict(path=str(source), sha256=sha(source), pi=case['pi'], exact_reviewed_pair=pair))
            assert observed == expected, (case['pi'], len(observed), len(expected))
        for filename, pi, dois in [
            ('suhas-exact-doi-openalex-response.json', 'Suhas KUMAR', {'10.21203/rs.3.rs-9465022/v1'}),
            ('alok-three-owned-exact-doi-openalex-response.json', 'Alok Prakash',
             {'10.1109/tvlsi.2017.2769125', '10.1007/978-3-319-93698-7_8', '10.1145/3241793.3241796'}),
        ]:
            response = ROOT / 'final-five-originals' / filename
            for work in read(response)['results']:
                assert work['doi'].lower().removeprefix('https://doi.org/') in dois
                retain(work, dict(path=str(response), sha256=sha(response), pi=pi, scope='Exact owned title or publisher-deposited Crossref corroborated DOI; no global author binding'))
        db.commit()
        after = dict(db.execute('SELECT id,body FROM works'))
        assert all(after.get(wid) == body for wid, body in originals.items())
    # Add only approved profile PIDs, retaining every preexisting complete person,
    # by-name edge and page value. Different complete observations stay separate.
    bindings = [case['binding'] for case in packet['cases']]
    pids = sorted({pid for binding in bindings for pid in binding.get('dblp', [])})
    source_raw = O.out_part(P.SCRATCH / 'ntu-full-bibliography-20261208/native-staged-final/overlay', KEY, 'raw', layout='school')
    bibliography = {}
    for filename, section in [('dblp-dump-persons-school.json.gz', 'persons'), ('dblp-dump-pages-school.json.gz', 'pages')]:
        target = raw / filename
        old = read(target)
        proposed = read(source_raw / filename)
        new = json.loads(json.dumps(old))
        added, conflicting = [], []
        candidates = pids if section == 'persons' else sorted({pub['key'] for pid in pids for pub in read(source_raw / 'dblp-dump-persons-school.json.gz')['persons'][pid].get('pubs', []) if pub['key'] in proposed['pages']})
        for identifier in candidates:
            assert identifier in proposed[section], identifier
            if identifier not in new[section]:
                new[section][identifier] = proposed[section][identifier]
                added.append(identifier)
            elif new[section][identifier] != proposed[section][identifier]:
                conflicting.append(identifier)
            if section == 'persons':
                for name, edges in proposed['by_name'].items():
                    if identifier in edges:
                        current = new['by_name'].setdefault(name, [])
                        if identifier not in current:
                            current.append(identifier)
        assert all(new[section][key] == value for key, value in old[section].items())
        if section == 'persons':
            assert all(set(value) <= set(new['by_name'][name]) for name, value in old['by_name'].items())
        with gzip.open(target, 'wt') as handle:
            json.dump(new, handle, ensure_ascii=False)
        bibliography[filename] = dict(approved_pids=pids, original_rows=len(old[section]), added=added, prior_objects_preserved=True, differing_observations_not_selected=conflicting, sha256=sha(target))
    assert canonical_state() == before
    seal = dict(school=KEY, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], canonical_inputs=before, baseline=baseline_refs,
                overlay=str(overlay), reviewed={p.name:sha(p) for p in reviewed.glob('*.json')}, raw_additions=additions,
                raw_variants_retained_without_overwrite=variants, retained_evidence_outside_accepted_scope=retained_unselected, canonical_raw_rows_retained=len(originals), bibliography=bibliography,
                scope='Only the29finite original-sourced identity cases plus exactSuhas and threeAlok ownedDOI raw metadata; every prior active raw blob/person/page/edge retained.')
    (OUT / 'preparation.json').write_text(json.dumps(seal, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(dict(phase='prepared', raw_additions=len(additions), raw_variants=len(variants), approved_dblp_pids=pids, output=str(OUT))), flush=True)


def seal():
    prepared = read(OUT / 'preparation.json')
    assert canonical_state() == prepared['canonical_inputs']
    reviewed = O.out_part(Path(prepared['overlay']), KEY, 'reviewed', layout='school')
    actual = {p.name:sha(p) for p in reviewed.glob('*.json')}
    assert {k:v for k,v in actual.items() if k != 'audit-identity.json'} == {k:v for k,v in prepared['reviewed'].items() if k != 'audit-identity.json'}
    frame_name=os.environ.get('NTU_STAGE5_IDENTITY_FRAME','final-identity-frame-v2')
    assert re.fullmatch(r'final-identity-frame-v\d+',frame_name)
    audit = ROOT / frame_name / 'audit-identity.json'
    signed = read(audit)
    assert signed.get('reviewer') and len(signed.get('verdicts', [])) == 50, 'Independent default identity verdicts required before final native seal.'
    frame_receipt=read(ROOT/frame_name/'receipt.json')
    assert signed['sample_hash']==frame_receipt['sample_hash'] and len(signed['population'])==frame_receipt['population']
    assert signed['n']==50 and signed['seed']=='ntu-identity-stage5-20261206'
    shutil.copy2(audit, reviewed / 'audit-identity.json')
    actual['audit-identity.json'] = sha(reviewed / 'audit-identity.json')
    sealed = dict(prepared, raw_preparation_code_commit=prepared['code_commit'], code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], reviewed=actual, preparation_sha256=sha(OUT / 'preparation.json'),identity_frame=frame_name,identity_frame_receipt_sha256=sha(ROOT/frame_name/'receipt.json'))
    (OUT / 'input-seal.json').write_text(json.dumps(sealed, ensure_ascii=False, indent=1) + '\n')
    print('NTU_FINAL_INPUTS_SEALED', flush=True)


def environment(overlay):
    return dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay), CS_ATLAS_HIERARCHY=str(overlay/'hierarchy'),
                CS_ATLAS_SCHOOLS_TREE=str(overlay/'school-data'), CS_ATLAS_CENSUS=str(overlay/'census'),
                CS_ATLAS_LISTINGS=str(overlay/'listings'), CS_ATLAS_PERIODS=str(overlay/'periods'), CS_ATLAS_CAPTURES=str(overlay/'captures'),
                CS_ATLAS_SCHOOL_CONFIGS=str(overlay/'schools'), CS_ATLAS_BUILD_DATE='2026-12-08')


def build():
    seal = read(OUT / 'input-seal.json')
    assert canonical_state() == seal['canonical_inputs']
    overlay = Path(seal['overlay'])
    reviewed = O.out_part(overlay, KEY, 'reviewed', layout='school')
    assert {p.name:sha(p)for p in reviewed.glob('*.json')} == seal['reviewed']
    bootstrap = str(Path(os.environ['CS_ATLAS_TOOLS'])/'school_web.py')
    command = 'import runpy,sys;runpy.run_path(sys.argv[1],run_name="trusted_school_web_bootstrap");from pihier.build import build;build("ntu")'
    subprocess.run([sys.executable, '-I', '-u', '-c', command, bootstrap], env=environment(overlay), check=True)
    assert canonical_state() == seal['canonical_inputs']
    derived = O.out_part(overlay, KEY, 'derived', layout='school')
    (OUT/'output-receipt.json').write_text(json.dumps(dict(school=KEY, job_id=os.environ['SLURM_JOB_ID'], attempt=ATTEMPT, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], input_seal_sha256=sha(OUT/'input-seal.json'), canonical_inputs_unchanged=True, ordinary_native_build=True, outputs={name:dict(path=str(derived/name),sha256=sha(derived/name))for name in NAMES}, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()),indent=1)+'\n')
    print('NTU_NATIVE_COMPLETE', flush=True)


def fresh():
    assert int(ATTEMPT.removeprefix('native-')) >= 5, 'Preserve native-04 and every prior attempt untouched'
    if int(ATTEMPT.removeprefix('native-'))>=6:
        assert os.environ.get('NTU_STAGE5_IDENTITY_FRAME')=='final-identity-frame-v3', 'Final source batch requires its independently reviewed new default frame'
    assert not OUT.exists(), 'A fresh attempt must use a new directory'
    prepare()
    seal()
    frozen = read(OUT/'input-seal.json')
    raw_baseline = OUT/'baseline/raw'
    raw_baseline.mkdir()
    refs = {}
    for name in ('pi-works.sqlite','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz'):
        source=P.data(name,KEY)
        expected=frozen['canonical_inputs'][str(source)]['fingerprint']
        assert C.fingerprint(source,False)==expected
        target=raw_baseline/name
        shutil.copy2(source,target)
        assert sha(source)==sha(target) and C.fingerprint(source,False)==expected
        refs[name]=dict(source=str(source),baseline=str(target),prior_sha256=sha(target),fingerprint=expected)
    (OUT/'raw-preimages.json').write_text(json.dumps(dict(school=KEY,input_seal_sha256=sha(OUT/'input-seal.json'),raw_preimages=refs,limit='Exact preimages captured while canonical raw stats match the freshly sealed input.'),indent=1)+'\n')
    old_argv=sys.argv
    sys.argv=[str(Path(__file__).with_name('seal_raw_candidates.py'))]
    try:
        runpy.run_path(sys.argv[0],run_name='__main__')
    finally:
        sys.argv=old_argv
    build()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['prepare','seal','build','fresh'])
    args = parser.parse_args()
    {'prepare':prepare, 'seal':seal, 'build':build, 'fresh':fresh}[args.phase]()
