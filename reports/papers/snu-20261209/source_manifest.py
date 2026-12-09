"""Fingerprint retained original SNU source captures after all writers stop."""
import hashlib
import json
from pathlib import Path

import atlas_paths as P

root = P.SCRATCH / 'snu-papers-20261209'
private = root / 'private-snu'
assert P.CODE.resolve() == private.resolve()
sources = [P.data(name, 'snu') for name in
           ('listings-captures.sqlite', 'school-captures.sqlite', 'dblp-dump-persons-school.json.gz',
            'dblp-dump-pages-school.json.gz', 'oa-author-stats.json.gz', 'openalex-sweep.sqlite')]
sources += [root / name for name in ('dblp-snu-homepages.json.gz', 'original-person-catalog.json.gz',
            'named-roster-homepage-proofs.json', 'homepage-identifier-proposals.json',
            'primary-email-proposals.json', 'official-email-proposals.json', 'self-spellings-review.json',
            'owned-pid-proposals.json', 'follow-url-approved.json', 'follow-url-held.json',
            'mixed-author-source.json', 'mixed-author-review.json')]
sources += sorted((root / 'primary-email-papers').glob('*'))
rows = []
for path in sources:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(2**20), b''):
            digest.update(chunk)
    rows.append(dict(path=str(path), sha256=digest.hexdigest(), bytes=path.stat().st_size))
dest = Path(__file__).resolve().parent / 'source-manifest.json'
dest.write_text(json.dumps(dict(school='snu', retained_under=str(root), keep_marker=str(root / 'KEEP'),
                              sources=rows, source_writers_stopped=True), indent=2) + '\n')
print(json.dumps(dict(sources=len(rows), retained_bytes=sum(r['bytes'] for r in rows))))
