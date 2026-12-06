"""Research stronger primary routes for remaining PKU identity cases."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.parse
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / 'original-sources'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
rows = json.loads(P.data('rows.json', 'pku').read_text())
targets = []
for name in ['刘云淮', '陆俊林', '李彤阳', '张牧涵', '潘亮铭', '詹乃军', '吴垠鋆']:
    matches = [r for r in rows if r['name'] == name and r.get('profile')]
    if not matches:
        continue
    row = max(matches, key=lambda r: r['observed'])
    url = row['capture_url'].split('id_/', 1)[-1]
    targets.append(dict(person=name, url=urllib.parse.urljoin(url, row['profile']),
                        named_roster_url=row['capture_url'], named_roster_sha256=row['sha256'], literal_profile_href=row['profile']))
targets += [dict(person=n, url=u, basis='Exact primary navigation href or named official-profile homepage declaration personally read') for n, u in [
    ('李彤阳', 'https://www.tongyangli.com/papers'),
    ('潘亮铭', 'https://liangmingpan.bio/publications/'),
    ('吴垠鋆', 'https://wuyinjun-1993.github.io/publications/'),
    ('曹东刚', 'https://caodg.github.io/caodg/'),
    ('唐希源', 'https://tangresearch.com/people/index.html'),
    ('唐希源', 'https://tangresearch.com/publication/index.html'),
    ('孙仲', 'http://scholar.pku.edu.cn/zhong_sun/publication'),
    ('陶耀宇', 'https://taoyaoyu.github.io/publications/'),
    ('马雷', 'https://maleilab.cn/publications.html'),
    ('谢广明', 'http://www2.coe.pku.edu.cn/subpaget.asp?id=376'),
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
    (OUT / 'next-primary-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('NEXT_PRIMARY', item['person'], item['url'], result[:2] if result else None, flush=True)
c.close()
# These seven full names were personally read literally in the owned originals;
# collection is a research query and does not bind any candidate or secondary ID.
overlay = ROOT / 'protocol-refresh' / 'overlay'
env = dict(os.environ, CS_ATLAS_CODE=str(overlay), CS_ATLAS_WORK=str(overlay),
           CS_ATLAS_HIERARCHY=str(overlay / 'hierarchy'), CS_ATLAS_SCHOOLS_TREE=str(overlay / 'school-data'),
           CS_ATLAS_CENSUS=str(overlay / 'census'), CS_ATLAS_LISTINGS=str(overlay / 'listings'),
           CS_ATLAS_PERIODS=str(overlay / 'periods'), CS_ATLAS_CAPTURES=str(overlay / 'captures'))
env['PKU_NEXT_BIBLIOGRAPHY'] = str(ROOT / 'next-owned-candidate-dblp-persons.json.gz')
code = """import sys,os;from pathlib import Path
sys.argv=['dblp_dump_persons.py','pku']
import dblp_dump_persons as D
names={'Yufei Ma','Bonan Yan','Hong Liu','Meng Li','Yaoyu Tao','Zhong Sun','Lei Ma'}
D.OUT=Path(os.environ['PKU_NEXT_BIBLIOGRAPHY'])
D.source_targets=lambda school:({'https://dblp.org/pid/32/333-2','https://dblp.org/pid/70/1726-4'},{D.base(n) for n in names})
D.main()
"""
subprocess.run([sys.executable, '-u', '-c', code], env=env, check=True)
print('NEXT_PRIMARY_RESEARCH_FINISHED', flush=True)
