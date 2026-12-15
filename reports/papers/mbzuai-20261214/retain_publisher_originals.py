"""Append unchanged source originals to the school store before referencing them.

This installs evidence only. It never copies native science or replaces an
existing original. Both complete publisher records are replayed after retention.
"""
import collections
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import atlas_paths as P
from pihier import primary_publications as R

assert P.overlay_main() is None, 'Retain canonical evidence through the canonical path router.'
out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
path = out / 'publisher-publications-proposal.json'
doc = json.loads(path.read_text())
source_dir = P.store('mbzuai') / 'metadata/publisher-publication-sources'
source_dir.mkdir(parents=True, exist_ok=True)
retained = {}
for review in doc['publications']:
    for field in ['publication', 'ownership', 'school_authorship']:
        source = review[field]['source']
        raw = Path(source['source_file']).read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        assert sha == source['sha256'] and len(raw) <= R.MAX_BYTES
        target = source_dir / (sha + ('.pdf' if source['format'] == 'pdf' else '.http-body'))
        if target.exists():
            assert target.read_bytes() == raw, 'Never replace an original source.'
        else:
            target.write_bytes(raw)
        source['source_file'] = str(target)
        retained[sha] = dict(path=str(target), original_url=source['url'], bytes=len(raw))
original_path = out / 'publisher-publications-initial-scratch-proposal.json'
if not original_path.exists():
    original_path.write_bytes(path.read_bytes())
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
# Identity checks use the preserved actual private PI frame. Its appointments
# are not granted here; the native builder subsequently applies them.
frame = json.loads((out.parent / 'before-pis.json').read_text())
ctx = SimpleNamespace(school='mbzuai', here=P.CODE, pid0={p['pi']: p for p in frame}, n=collections.Counter())
projected = [R.project(ctx, review, {}) for review in doc['publications']]
(out / 'publisher-publications-replay.json').write_text(json.dumps(dict(worker_only=True, independent_population_acceptance=False,
    retained_prior_independent_sources=True, projected=projected,
    input_sha256=hashlib.sha256(path.read_bytes()).hexdigest()), ensure_ascii=False, indent=2) + '\n')
(out / 'canonical-publisher-originals-retained.json').write_text(json.dumps(retained, indent=2) + '\n')
print(json.dumps(dict(retained_originals=len(retained), replayed_records=len(projected))), flush=True)
