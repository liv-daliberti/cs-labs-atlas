"""Install pinned inputs and retained bibliography metadata into a private trial."""
import gzip
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P

private = Path(os.environ['CISPA_PRIVATE_ROOT']).resolve()
out = Path(os.environ['CISPA_REPORT'])
snapshot = Path(os.environ['CS_ATLAS_SNAPSHOT'])
for src in (snapshot / P.reviewed_rel('cispa', '')).glob('*.json'):
    dst = P.data_w(src.name, 'cispa')
    assert not dst.is_symlink() and dst.resolve().is_relative_to(private)
    shutil.copy2(src, dst)
for name, src in [('identity-bindings-school.json', out / 'identity-bindings-worker-candidate.json'),
                  ('dblp-dump-persons-school.json.gz', out / 'dblp-persons.json.gz')]:
    dst = P.data_w(name, 'cispa')
    assert dst.resolve().is_relative_to(private)
    shutil.copy2(src, dst)
meta = json.load(gzip.open(out / 'integration-dblp-xml.json.gz', 'rt'))
with gzip.open(P.data_w('dblp-dump-pages-school.json.gz', 'cispa'), 'wt') as stream:
    json.dump(dict(dump=P.DBLP_DUMP_XML.name, pages=meta['pages']), stream)
print('Private inputs installed; identity and paper acceptance remain pending review.', flush=True)
