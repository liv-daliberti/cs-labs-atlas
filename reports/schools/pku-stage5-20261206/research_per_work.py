"""Retain exact first-party publication/date sources for held global scopes."""
import hashlib
import json
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
receipts = []
for name, url, basis in [
    ('马宇飞', 'http://scholar.pku.edu.cn/yufei.ma/publication', 'Literal Publication navigation in individually named institutional homepage2cf45cfa3f036fd533ef18176dc9cf51d6e51bda6bb6b4af2e34691704e4bd96'),
    ('马宇飞', 'http://scholar.pku.edu.cn/yufei.ma/biography', 'Literal Biography navigation in the same original'),
    ('孙仲', 'https://arxiv.org/abs/2606.15322', 'Exact arXiv identifier in original official DBLP record and original indexed paper; publication-date source only'),
    ('陈立军', 'https://cs.pku.edu.cn/info/1062/1611.htm', 'Literal individually named professor profile href retained in current census source; no inferred homepage'),
    ('陈立军', 'https://api.crossref.org/works/10.4304/jcp.6.7.1307-1318', 'Exact DOI in full held eight-record authority; seek actual primary article contact/biography, no binding'),
    ('马宇飞', 'https://api.crossref.org/works/10.1007/978-981-92-4805-6_42', 'Exact indexed2026 chapter DOI; seek actual primary original without inheriting held global PID'),
    ('马宇飞', 'https://api.crossref.org/works/10.1109/isscc49663.2026.11409100', 'Exact indexed2026 conference DOI; publisher-deposited original resource lookup only'),
    ('陈立军', 'http://ojs.academypublisher.com/index.php/jcp/article/view/3659', 'Literal primary resource URL deposited for exact DOI10.4304/jcp.6.7.1307-1318; public page only, stop on challenge'),
    ('马宇飞', 'https://link.springer.com/chapter/10.1007/978-981-92-4805-6_42', 'Literal primary chapter resource URL in publisher deposit; public author metadata only, no paywall bypass'),
    ('王润声', 'https://arxiv.org/pdf/2605.20287', 'Exact indexed FusionCell original; inspect actual author contact for narrow positive work ownership'),
    ('王润声', 'https://arxiv.org/pdf/2601.22090', 'Exact indexed ReactEMG Stroke original; inspect unresolved whole-PID scope, no subject-based namesake inference'),
]:
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(person=name, url=url, basis=basis, stock_result=result)
    if row:
        status, sha, raw, content_type = row
        body = zlib.decompress(raw)
        assert hashlib.sha256(body).hexdigest() == sha
        path = ROOT / 'original-sources' / (sha + ('.pdf' if body.startswith(b'%PDF') else '.raw'))
        path.write_bytes(body)
        item.update(status=status, sha256=sha, path=str(path), content_type=content_type)
    receipts.append(item)
    (ROOT / 'original-sources' / 'per-work-primary-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('PER_WORK_PRIMARY', name, url, result[:2] if result else None, flush=True)
c.close()
