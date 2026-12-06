"""Follow only retained named profile hrefs and read literal own-page links."""
import hashlib
import json
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / 'original-sources'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
targets = json.loads((ROOT / 'literal-profile-targets.json').read_text())
targets += [dict(person=n, url=u, basis='Literal own-homepage/publication declaration personally read in exact original named official source') for n, u in [
    ('刘瑜', 'https://www.irsgis.pku.edu.cn/sz/gis/130076.htm'),
    ('唐希源', 'https://tangresearch.com/'),
    ('孙仲', 'http://scholar.pku.edu.cn/zhong_sun'),
    ('李萌', 'https://mengli.me/'),
    ('陶耀宇', 'https://taoyaoyu.me/'),
    ('马雷', 'https://maleilab.cn/'),
    ('王龙', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=83'),
    ('谢广明', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=68'),
]]
receipts = []
for item in targets:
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
    (OUT / 'literal-profile-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('LITERAL_PROFILE', item['person'], item['url'], result[:2] if result else None, flush=True)
c.close()
