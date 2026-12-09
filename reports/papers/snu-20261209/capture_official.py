"""Capture literal current official profile links before slow legacy lab hosts."""
import collections
import json
from urllib.parse import urlsplit

import atlas_paths as P
import school_config as S
import school_web as W

root = P.SCRATCH / 'snu-papers-20261209'
assert P.CODE.resolve() == (root / 'private-snu').resolve()
targets = json.loads((root / 'official-targets.json').read_text())
priority = {'cse.snu.ac.kr': 0, 'gsds.snu.ac.kr': 1, 'ece.snu.ac.kr': 2, 'gsai.snu.ac.kr': 3}
targets.sort(key=lambda r: (r['source']['kind'] == 'emeritus', priority.get(urlsplit(r['url']).hostname, 9), not r['url'].startswith('https://'), r['url']))
db = W.con('snu')
counts = collections.Counter()
for index, target in enumerate(targets):
    url = target['url']
    host = urlsplit(url).hostname
    assert host in priority and S.host_use('snu', host) == 'live'
    result = W.live(db, url)
    counts[str(result[0]) if result else 'policy_deferred'] += 1
    print(json.dumps(dict(index=index + 1, total=len(targets), name=target['name'], url=url,
                          status=result[0] if result else None, counts=dict(counts)), ensure_ascii=False), flush=True)
print(json.dumps(dict(complete=True, counts=dict(counts))), flush=True)
