"""Freeze the final private audit populations after coherent verification."""
import hashlib
import json
import os
import shutil
from pathlib import Path
import atlas_paths as P
import stage_audit as A

out = Path(os.environ['CISPA_REPORT'])
summary = json.loads((out / 'coherent-trial-summary.json').read_text())
assert summary['pis'] == 81 and summary['paper_links'] == 2180
assert P.CODE.resolve() == Path(os.environ['CISPA_PRIVATE_ROOT']).resolve()
round_number = int(os.environ.get('CISPA_WEBSITE_AUDIT_ROUND', '1'))
classes = [('websites', f'cispa-websites-20261214-r{round_number}')]
if round_number == 1:
    classes.append(('identity', 'cispa-identity-20261214-r1'))
for cls, seed in classes:
    suffix = '' if round_number == 1 else f'-r{round_number}'
    frozen = out / (cls + '-final-draw' + suffix)
    assert not frozen.exists(), 'Preserve each draw; never replace an existing frozen packet.'
    frozen.mkdir()
    previous = A.load('cispa', cls)
    if previous:
        (frozen / ('previous-audit-' + cls + '.json')).write_text(json.dumps(previous, ensure_ascii=False, indent=2) + '\n')
    audit = A.draw('cispa', cls, 'codex-cispa-1214', seed=seed)
    names = ['pis.json', 'census-faculty.json', 'lab-websites.json', 'identity-bindings-school.json',
             'census-overrides-school.json', 'dblp-ids.json', 'pi-publication-lists.json', 'census-name-aliases.json']
    for name in names:
        source = P.data(name, 'cispa')
        if source.exists():
            shutil.copy2(source, frozen / name)
    (frozen / ('audit-' + cls + '.json')).write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n')
    (frozen / 'review.md').write_text(A.review_page('cispa', cls))
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in frozen.iterdir() if p.is_file()}
    (frozen / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(cls=cls, population=len(audit['population']), sample=len(audit['sample']),
                          seed=audit['seed'], sample_hash=audit['sample_hash'], frozen=str(frozen))))
