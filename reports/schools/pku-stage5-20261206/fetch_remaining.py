"""Fetch only retained PI-profile URLs and explicitly declared own homepages."""
import hashlib
import json
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / 'original-sources'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
pis = {p['pi']: p for p in json.loads((ROOT / 'admitted' / 'pis.json').read_text())}
retained = json.loads((ROOT / 'remaining-official-source-inventory.json').read_text())
known = {r['sha256'] for r in retained}
items = json.loads((ROOT / 'protocol-refresh' / 'pre-native-gates.json').read_text())['5']['items']
names = {s.split(':')[0] for s in items if 'no DBLP' in s}
urls = [dict(person=n, url=pis[n]['piBasis']['url'], basis='Exact admitted official PI basis URL', expected_historical_sha256=pis[n]['piBasis']['sha256'])
        for n in sorted(names) if pis[n]['piBasis']['sha256'] not in known]
urls += [dict(person=n, url=u, basis='Explicit personal-homepage declaration personally read in original official profile') for n, u in [
    ('黄舟', 'https://faculty.pku.edu.cn/huangzhou'),
    ('马宇飞', 'http://scholar.pku.edu.cn/yufei.ma'),
    ('燕博南', 'http://bonany.cc'),
    ('谢广明', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=58'),
    ('刘宏', 'https://www.ece.pku.edu.cn/info/1046/2460.htm'),
    ('侯艳', 'https://sph.pku.edu.cn/info/1776/5682.htm'),
    ('李阿明', 'https://www.coe.pku.edu.cn/jzyg/qbjylb/921650.htm'),
]]
receipts = []
for item in urls:
    result = W.live(c, item['url'], same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (item['url'],)).fetchone()
    receipt = {**item, 'stock_result': result, 'original_db': str(ROOT / 'research-captures.sqlite')}
    if row:
        status, sha, raw, content_type = row
        body = zlib.decompress(raw)
        assert hashlib.sha256(body).hexdigest() == sha
        path = OUT / (sha + '.raw')
        path.write_bytes(body)
        receipt.update(status=status, sha256=sha, path=str(path), content_type=content_type)
    receipts.append(receipt)
    (OUT / 'remaining-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('REMAINING_PRIMARY', item['person'], item['url'], result[:2] if result else None, flush=True)
c.close()
