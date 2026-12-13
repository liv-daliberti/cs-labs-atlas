"""Freeze current reviewed inputs and build each census in a private overlay."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

import atlas_paths as P

SCHOOLS = ('pku', 'usc', 'stonybrook', 'northwestern', 'mbzuai')
REPO = Path(__file__).resolve().parents[3]
RUN = P.SCRATCH / 'stage2-five-1213'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def freeze(src, dst):
    value = src.read_bytes()
    if dst.is_symlink():
        dst.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)
    assert dst.parent.resolve().is_relative_to(RUN.resolve()), dst
    dst.write_bytes(value)
    return dict(source=str(src), frozen=str(dst), sha256=hashlib.sha256(value).hexdigest())


def main():
    RUN.mkdir(parents=True, exist_ok=True)
    manifest = dict(code_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(), schools={})
    for key in SCHOOLS:
        root = RUN / key
        overlay = root / 'overlay'
        root.mkdir(exist_ok=True)
        subprocess.run([P.PY, str(REPO / 'tools/overlay_root.py'), key, '--out', str(overlay), '--worktree', str(REPO), '--private'], check=True)
        reviewed = P.school_part(key, 'reviewed')
        entries = []
        for src in sorted(reviewed.rglob('*')):
            if src.is_file():
                entries.append(freeze(src, P.reviewed_path(str(src.relative_to(reviewed)), key, code=overlay)))
        # Freeze shared reviewed files too: builders may consult school-specific slices.
        shared = Path(P.HIERARCHY) / 'reviewed'
        for src in sorted(shared.rglob('*.json')):
            entries.append(freeze(src, overlay / 'hierarchy/reviewed' / src.relative_to(shared)))
        charter = P.SCHOOL_CONFIGS / (key + '.toml')
        frozen_charter = root / (key + '.toml')
        entries.append(freeze(charter, frozen_charter))
        inputs = []
        for name in ('rows.json', 'cs-related-candidates.json', 'dblp-ids.json', 'homepage-identity.json'):
            src = P.data(name, key)
            inputs.append(dict(name=name, source=str(src), sha256=sha(src)))
        outputs = {}
        for name in ('census-faculty.json', 'listings.json', 'collection.json.gz', 'census-report.md'):
            src = P.data(name, key)
            outputs[name] = dict(source=str(src), sha256=sha(src))
            if src.is_file():
                freeze(src, root / 'before' / name)
        manifest['schools'][key] = dict(reviewed=entries, inputs=inputs, outputs=outputs)
        print(key, 'frozen reviewed files', len(entries), flush=True)
    (RUN / 'input-manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')


if __name__ == '__main__':
    main()
