"""Freeze real coherent populations and standard independent review draws."""
import hashlib
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P
import stage_audit as A

out = Path(os.environ['MBZUAI_REPORT'])
summary = json.loads((out / 'coherent-trial-summary.json').read_text())
assert summary['pis'] == 109 and summary['paper_links'] > 0
assert P.CODE.resolve() == Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
assert not A.findings('mbzuai', 'homes')[0], 'Review any actual home population change; never silently redraw.'
for cls in ['websites', 'identity']:
    frozen = out / (cls + '-final-draw')
    assert not frozen.exists(), 'Preserve every actual draw and verdict.'
    frozen.mkdir()
    previous = A.load('mbzuai', cls)
    if previous:
        (frozen / ('previous-audit-' + cls + '.json')).write_text(json.dumps(previous, ensure_ascii=False, indent=2) + '\n')
    audit = A.draw('mbzuai', cls, 'codex-mbzuai-1214', seed=f'mbzuai-{cls}-20261214-r1')
    if cls == 'identity':
        assert set(audit['population']) == {'Yuanzhi Li', 'Zhiqiang Xu'}
    for name in ['pis.json', 'census-faculty.json', 'lab-websites.json', 'identity-bindings-school.json',
                 'census-overrides-school.json', 'dblp-ids.json', 'pi-publication-lists.json',
                 'census-name-aliases.json', 'person-website-review.json']:
        source = P.data(name, 'mbzuai')
        if source.exists():
            shutil.copy2(source, frozen / name)
    (frozen / ('audit-' + cls + '.json')).write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n')
    (frozen / 'review.md').write_text(A.review_page('mbzuai', cls))
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in frozen.iterdir() if p.is_file()}
    (frozen / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(cls=cls, population=len(audit['population']), sample=len(audit['sample']),
                          seed=audit['seed'], sample_hash=audit['sample_hash'], frozen=str(frozen))))
