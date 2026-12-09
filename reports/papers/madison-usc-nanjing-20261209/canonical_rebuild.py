"""Rebuild the coupled canonical package after exact preimage and source checks."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess

import atlas_paths as P
import incremental_build


def sha(path):
    return hashlib.file_digest(Path(path).open('rb'), 'sha256').hexdigest()


def main(school):
    root = P.SCRATCH / 'madison-usc-nanjing-20261209'
    prep = json.loads((root / f'{school}-preparation.json').read_text())
    private = Path(prep['private_root'])
    assert P.CODE.resolve() != private.resolve(), 'This delivery must use canonical data'
    verification = json.loads((root / f'{school}-native-verification.json').read_text())
    assert verification['status'] == 'pass'
    for record in prep['canonical_preimages'].values():
        assert sha(record['source']) == record['sha256'], ('Canonical preimage moved', record['source'])
    for source, record in prep['materialized_reviewed'].items():
        # The sole intended reviewed-input change is the restored USC facts.
        expected = sha(record['frozen'])
        assert sha(source) == expected, ('Reviewed source changed after private verification', source)
    backup = root / 'canonical-before-rebuild' / school
    backup.mkdir(parents=True, exist_ok=False)
    backed_up = []
    for name in (*incremental_build.OUTPUTS, '.incremental-build.json'):
        source = P.data('report.json', school).parent / name
        if source.exists():
            target = backup / name
            shutil.copy2(source, target)
            backed_up.append(dict(name=name, source=str(source), sha256=sha(target)))
    (backup / 'MANIFEST.json').write_text(json.dumps(dict(files=backed_up), indent=2)+'\n')
    subprocess.run([str(P.PY), str(P.TOOLS / 'incremental_build.py'), school, '--force'], check=True)
    validation = root / f'canonical-{school}-native-validation.json'
    subprocess.run([str(P.PY), str(P.TOOLS / 'validate.py'), school, '--json', str(validation)], check=True)
    spec = importlib.util.spec_from_file_location('_canonical_verify', Path(__file__).with_name('verify_native.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.verify(school, canonical=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=('uwmadison', 'usc'))
    main(parser.parse_args().school)
