"""Detach private reviewed inputs and install retained bulk bibliography metadata."""
import gzip
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
import atlas_paths as P

out = Path(os.environ['TU_REPORT'])
private = Path(os.environ['TU_PRIVATE_ROOT']).resolve()
if '--metadata' not in sys.argv:
    reviewed = P.school_part('tuwien', 'reviewed')
    for path in reviewed.iterdir():
        if path.is_symlink():
            raw = path.read_bytes()
            path.unlink()
            path.write_bytes(raw)
    entries = {}
    for name in ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'census-faculty.json']:
        path = P.data(name, 'tuwien')
        entries[name] = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        shutil.copy2(path, out / ('before-' + name))
    (out / 'baseline.json').write_text(json.dumps(entries, indent=2) + '\n')
else:
    dst = P.data_w('dblp-dump-persons-school.json.gz', 'tuwien')
    assert dst.resolve().is_relative_to(private)
    shutil.copy2(out / 'dblp-persons.json.gz', dst)
    meta = json.load(gzip.open(out / 'integration-dblp-xml.json.gz', 'rt'))
    with gzip.open(P.data_w('dblp-dump-pages-school.json.gz', 'tuwien'), 'wt') as stream:
        json.dump({'dump': P.DBLP_DUMP_XML.name, 'pages': meta['pages']}, stream)
