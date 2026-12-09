"""Bounded first-party homepage capture; disjoint hosts per worker, no redirects."""
import collections
import hashlib
import json
import os
from urllib.parse import urlsplit

import atlas_paths as P
import school_config as S
import school_web as W

root = P.SCRATCH / 'snu-papers-20261209'
shard = int(os.environ['SLURM_ARRAY_TASK_ID'])
assert P.CODE.resolve() == (root / ('capture-' + str(shard))).resolve()
targets = json.loads((root / os.environ.get('SNU_CAPTURE_TARGETS', 'homepage-targets.json')).read_text())
mine = [r for r in targets if int.from_bytes(hashlib.sha256((urlsplit(r['url']).hostname or '').encode()).digest()[:4], 'big') % 4 == shard]
db = W.con('snu')
counts = collections.Counter()
for index, target in enumerate(mine):
    url = target['url']
    host = urlsplit(url).hostname
    if S.host_use('snu', host) != 'live':
        counts['charter_deferred'] += 1
        continue
    # Keep the normal robots policy; this lock only coordinates request timing.
    with W.shared_origin_slot(host, 2):
        result = W.live(db, url, min_delay=2)
    counts[str(result[0]) if result else 'policy_deferred'] += 1
    print(json.dumps(dict(index=index + 1, total=len(mine), pi=target['pi'], url=url,
                          status=result[0] if result else None, counts=dict(counts)), ensure_ascii=False), flush=True)
print(json.dumps(dict(complete=True, counts=dict(counts))), flush=True)
