"""Fetch concrete literal first-party navigation and indexed original papers."""
import hashlib
import json
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
receipts = []
targets = [
    ('王启宁', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=239', 'Literal Homepage navigation in named owned profile4af2eebd440e22a31710b95c335febdb3903df55e658b9b1a3da14a9d430f4c9'),
    ('王启宁', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=472', 'Literal Publications navigation in the same original'),
    ('王龙', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=392', 'Literal academic-news navigation in named owned profile4aa282c9954da24c98f3cdeeb43f128c62973a6d2eed890cfd5e1bbafe5c790e'),
    ('王龙', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=681', 'Literal own intelligent-control laboratory link in the same original'),
    ('马宇飞', 'https://arxiv.org/pdf/2407.07436', 'Concrete indexed CoRR work independently flagged for original authorship scope check'),
    ('孙仲', 'https://arxiv.org/pdf/2606.15322', 'Concrete indexed owned analog-computing work; original authorship check only'),
]
for name, url, basis in targets:
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(person=name, url=url, basis=basis, stock_result=result, original_db=str(ROOT / 'research-captures.sqlite'))
    if row:
        status, sha, raw, content_type = row
        body = zlib.decompress(raw)
        assert hashlib.sha256(body).hexdigest() == sha
        path = ROOT / 'original-sources' / (sha + ('.pdf' if body.startswith(b'%PDF') else '.raw'))
        path.write_bytes(body)
        item.update(status=status, sha256=sha, path=str(path), content_type=content_type)
    receipts.append(item)
    (ROOT / 'original-sources' / 'followup-primary-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('FOLLOWUP_PRIMARY', name, url, result[:2] if result else None, flush=True)
c.close()
