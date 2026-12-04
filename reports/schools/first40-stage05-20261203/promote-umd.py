"""Promote exact passing native packages after their reviewed decisions land.

Run --plan first, then --apply in the canonical paths.sh environment. Original
producer provenance and all overwritten bytes are retained. No gate is waived.
"""

import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import atlas_paths as P
import overlay_root as O
import school_closeout as C


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def promote(apply):
    assert P.overlay_main() is None, 'Use canonical data paths.'
    root = P.SCRATCH / 'first40-stage05-20261203'
    output = root / 'promotion-umd-after-stage2'
    output.mkdir(exist_ok=True)
    plan_path = output / 'plan.json'
    frozen = json.loads(plan_path.read_text()) if apply else None
    destination = output / ('applied.json' if apply else 'plan.json')
    assert not destination.exists(), destination
    rows, checks = [], []
    for school in ('umd',):
        evidence = root / 'repair-batch10' / school
        seal = json.loads((evidence / 'repair-input-seal.json').read_text())
        receipt = json.loads((evidence / 'repair-output-receipt.json').read_text())
        gates = json.loads((evidence / 'repair-gates.json').read_text())
        assert receipt['canonical_unchanged'] and not receipt['changed_inputs']
        assert gates['all_0_to_5_pass']
        assert all(gates['gates'][str(i)]['gate'] == 'pass' for i in range(6))
        # These reviewed Stage2 source-extraction changes did not affect this
        # native producer. The exact diff is retained with the applied receipt.
        changed_code = subprocess.check_output(
            ['git', '-C', str(Path.cwd()), 'diff', '--name-only',
             seal['code_commit'], 'HEAD', '--', 'tools'], text=True).splitlines()
        assert set(changed_code) <= {'tools/cs_related_school.py', 'tools/listing_formats.py', 'tools/census_build.py'}, changed_code
        specs = C.input_specs(school)
        repaired = {str(P.data(name, school)): row['sha256']
                    for name, row in seal['reviewed_patches'].items()}
        for filename, original in seal['canonical_inputs'].items():
            path = Path(filename)
            if path.name == school + '.toml' and 'atlas-code-' in filename:
                path = P.SCHOOL_CONFIGS / path.name
            content = specs.get(str(path), {}).get('content',
                                                    'sha256' in (original or {}))
            actual = C.fingerprint(path, content)
            if str(path) in repaired:
                landed = actual is not None and actual.get('sha256') == repaired[str(path)]
                assert landed if apply else (landed or actual == original), path
            else:
                assert actual == original, ('Input changed; reconcile before delivery', path)
        overlay = Path(seal['overlay'])
        baseline = json.loads((overlay / O.RECEIPT).read_text())
        current = O.main_hashes(P.CODE, school, layout=O.layout_of())
        for name, fingerprint in receipt['outputs'].items():
            if fingerprint is None:
                continue
            source = O.out_part(overlay, school, 'derived', layout=O.layout_of()) / name
            target = P.data(name, school)
            assert overlay.resolve() in source.resolve().parents
            assert C.fingerprint(source) == fingerprint, source
            relative = str(target.relative_to(P.CODE.parent)) if O.layout_of() == 'school' else str(target.relative_to(P.CODE))
            assert current.get(relative) == baseline.get(relative), target
            rows.append(dict(school=school, name=name, source=str(source), destination=str(target),
                             before=C.fingerprint(target), after=fingerprint))
        for name, candidate in (
                ('dblp-dump-persons-school.json.gz', 'refreshed-dblp-persons-school.json.gz'),
                ('dblp-dump-pages-school.json.gz', 'refreshed-dblp-pages-school.json.gz')):
            source, target = root / school / candidate, P.data(name, school)
            assert C.fingerprint(target, False) == seal['canonical_inputs'][str(target)], target
            rows.append(dict(school=school, name=name, source=str(source), destination=str(target),
                             before=C.fingerprint(target), after=C.fingerprint(source)))
        checks.append(dict(school=school, producer_commit=seal['code_commit'],
                           unchanged_tool_exceptions=changed_code,
                           reviewed_sha256=repaired, input_seal_sha256=sha(evidence / 'repair-input-seal.json'),
                           output_receipt_sha256=sha(evidence / 'repair-output-receipt.json')))
    if apply:
        assert rows == frozen['rows'] and checks == frozen['checks'], 'Frozen plan changed'
        # Preflight every source/destination before changing any canonical byte.
        for row in rows:
            assert C.fingerprint(row['source']) == row['after']
            assert C.fingerprint(row['destination']) == row['before']
            assert not (output / 'before' / row['school'] / row['name']).exists()
        for row in rows:
            source, target = Path(row['source']), Path(row['destination'])
            backup = output / 'before' / row['school'] / row['name']
            backup.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                shutil.copy2(target, backup)
                assert C.fingerprint(backup) == row['before']
            temporary = target.with_name(target.name + '.first40-stage5-delivery')
            assert not temporary.exists()
            shutil.copyfile(source, temporary)
            temporary.replace(target)
            assert C.fingerprint(target) == row['after']
    destination.write_text(json.dumps(dict(at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                                          applied=apply, rows=rows, checks=checks), indent=2) + '\n')
    print(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--plan', action='store_true')
    action.add_argument('--apply', action='store_true')
    promote(parser.parse_args().apply)
