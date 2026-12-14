"""Install pinned inputs and retained bibliography metadata into a private trial."""
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P

private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
out = Path(os.environ['MBZUAI_REPORT'])
inputs = Path(os.environ['MBZUAI_INPUTS_ROOT'])
for name, digest in json.loads((inputs / 'MANIFEST.json').read_text()).items():
    assert hashlib.sha256((inputs / name).read_bytes()).hexdigest() == digest, name
snapshot = Path(os.environ['CS_ATLAS_SNAPSHOT'])
site_names = {'lab-websites.json', 'person-website-review.json'}
retain_sites = os.environ.get('MBZUAI_RETAIN_PRIVATE_SITE_CANDIDATES') == '1'
if retain_sites:
    # The afterok predecessor authors this actual source batch. Freeze its
    # exact bytes before any native build; independent review follows the build.
    assert (out / 'rendered-source-candidate-summary.json').exists()
    frozen_sites = out / 'trial-site-inputs-v1'
    assert not frozen_sites.exists(), 'Never replace a frozen source population.'
    frozen_sites.mkdir()
    for name in sorted(site_names):
        source = P.data(name, 'mbzuai')
        assert source.resolve().is_relative_to(private)
        shutil.copy2(source, frozen_sites / name)
    (frozen_sites / 'MANIFEST.json').write_text(json.dumps({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in frozen_sites.iterdir()}, indent=2) + '\n')
for src in (snapshot / P.reviewed_rel('mbzuai', '')).glob('*.json'):
    if retain_sites and src.name in site_names:
        continue
    dst = P.school_part('mbzuai', 'reviewed') / src.name
    assert not dst.is_symlink() and dst.resolve().is_relative_to(private)
    shutil.copy2(src, dst)
for name, src in [('identity-bindings-school.json', inputs / 'identity-bindings-worker-candidate.json'),
                  ('pi-publication-lists.json', inputs / 'pi-publication-lists-worker-candidate.json'),
                  ('dblp-dump-persons-school.json.gz', inputs / 'dblp-persons.json.gz')]:
    dst = P.data_w(name, 'mbzuai')
    assert dst.resolve().is_relative_to(private)
    shutil.copy2(src, dst)
meta = json.load(gzip.open(inputs / 'integration-dblp-xml.json.gz', 'rt'))
with gzip.open(P.data_w('dblp-dump-pages-school.json.gz', 'mbzuai'), 'wt') as stream:
    json.dump(dict(dump=P.DBLP_DUMP_XML.name, pages=meta['pages']), stream)
# This index is compiled from the independently reviewed binding layer, not a
# second heuristic pass over names. Multiple selected profiles remain in the
# binding itself; ORCID-only and per-work identities deliberately have no PID.
bindings = json.loads((inputs / 'identity-bindings-worker-candidate.json').read_text())
persons = json.load(gzip.open(inputs / 'dblp-persons.json.gz', 'rt'))['persons']
index = {}
for name, binding in bindings.items():
    pid = next(iter(binding['dblp']), None)
    index[name] = dict(pid=pid, basis='independently_reviewed_source_binding' if pid else 'positive_alternative_identity',
                       url=pid, sha256=meta['profiles'][pid]['sha256'] if pid else None,
                       quote=persons[pid]['names'][0] if pid else 'Exact ORCID or source-owned per-work identity; no global DBLP binding.',
                       names=persons[pid]['names'] if pid else [], orcid=binding['orcid'],
                       n_window=sum(2016 <= int(p.get('year') or 0) <= 2026 for p in persons[pid]['pubs']) if pid else 0)
P.data_w('dblp-ids.json', 'mbzuai').write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')
print('Private inputs installed; identity and paper acceptance remain pending review.', flush=True)
