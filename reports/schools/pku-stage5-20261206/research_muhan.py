"""Read literal owned-source links for the remaining admitted weak Muhan PID."""
import hashlib
import json
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / 'original-sources'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
receipts = []
for url, basis in [
    ('https://sai.pku.edu.cn/znxyenglish/info/1362/2656.htm', 'Existing independently reviewed literal English faculty-profile URL; availability check only'),
    ('https://muhanzhang.github.io/', 'Literal personal homepage href in retained owned lab people original 632c87d9b43e1e8606a5c1683a17a1ecaab9c665b2863a8f53b878add5d14dc8'),
    ('https://mulabpku.com/author/muhan-zhang/', 'Literal named faculty href in the same retained original'),
    ('https://mulabpku.com/publication', 'Literal publication navigation href in the same retained original'),
]:
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(person='张牧涵', url=url, basis=basis, stock_result=result, original_db=str(ROOT / 'research-captures.sqlite'))
    if row:
        status, sha, raw, content_type = row
        body = zlib.decompress(raw)
        assert hashlib.sha256(body).hexdigest() == sha
        path = OUT / (sha + '.raw')
        path.write_bytes(body)
        item.update(status=status, sha256=sha, path=str(path), content_type=content_type)
    receipts.append(item)
    (OUT / 'muhan-primary-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('MUHAN_PRIMARY', url, result[:2] if result else None, flush=True)
c.close()
