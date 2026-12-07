"""Read captured 2026 works for exact-work discovery; never bind author IDs."""
import collections
import gzip
import hashlib
import json
import re
import sqlite3
import zlib

import atlas_paths as P

ROOT = P.SCRATCH / 'stage5-pku-20261206'
OUT = ROOT / 'current-year-work-discovery.json.gz'
assert not OUT.exists(), 'Immutable discovery export already exists'
# Research leads only; these spellings are not positive alias decisions.
names = {'孙仲': 'Zhong Sun', '马宇飞': 'Yufei Ma', '王润声': 'Runsheng Wang',
         '侯艳': 'Yan Hou', '隋尧': 'Yao Sui', '苏祺': 'Qi Su', '李阿明': 'Aming Li',
         '黄舟': 'Zhou Huang', '刘瑜': 'Yu Liu', '马郓': 'Yun Ma', '王龙': 'Long Wang',
         '迟惠生': 'Huisheng Chi', '杨芙清': 'Fuqing Yang', '陈立军': 'Lijun Chen',
         '陶耀宇': 'Yaoyu Tao', '马雷': 'Lei Ma'}


def name_tokens(name):
    return tuple(sorted(re.findall('[a-z]+', re.sub(r'\s+\d{4}$', '', name.casefold()))))


targets = {name_tokens(v): k for k, v in names.items()}
source = P.data('openalex-sweep.sqlite', 'pku')
c = sqlite3.connect('file:' + str(source) + '?mode=ro', uri=True)
coverage = c.execute('select year,count(*),sum(n),max(count) from pages group by year order by year').fetchall()
pages, matches = [], []
counts = collections.Counter()
for year, page, fetched, body in c.execute('select year,page,fetched_at,body from pages where year=2026 order by page'):
    works = json.loads(zlib.decompress(body))
    pages.append(dict(year=year, page=page, fetched_at=fetched, rows=len(works), compressed_source_sha256=hashlib.sha256(body).hexdigest()))
    for work in works:
        found = set()
        for author in work.get('authorships') or []:
            raw = author.get('raw_author_name') or (author.get('author') or {}).get('display_name') or ''
            if raw in names:
                found.add(raw)
            elif name_tokens(raw) in targets:
                found.add(targets[name_tokens(raw)])
        if found:
            counts.update(found)
            matches.append(dict(research_leads=sorted(found), original_captured_work=work))
c.close()
OUT.write_bytes(gzip.compress(json.dumps(dict(source=str(source), scope='Captured institutional sweep2026 pages only; no exhaustiveness, identity, affiliation or paper-admission verdict',
                                            research_name_leads=names, all_captured_year_coverage=coverage,
                                            captured_2026_pages=pages, matches=matches), ensure_ascii=False).encode(), mtime=0))
print('CURRENT_CAPTURED_WORK_DISCOVERY', dict(counts), len(matches), hashlib.sha256(OUT.read_bytes()).hexdigest(), flush=True)
