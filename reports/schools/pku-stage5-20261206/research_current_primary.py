"""Retain primary author blocks for unresolved PKU ownership routes."""
import hashlib
import json
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
TARGETS = [
    ('刘瑜', 'https://arxiv.org/pdf/2506.13678', 'Exact selected full DBLP record: Gravity-informed Spatiotemporal Transformer; inspect actual contact against individually named official profile.'),
    ('刘瑜', 'https://arxiv.org/pdf/2604.09462', 'Exact selected full DBLP record: Adaptor; inspect whole-person scope without subject-only judgment.'),
    ('马郓', 'https://arxiv.org/pdf/2605.20295', 'Exact selected full DBLP Quant.npu record; inspect actual author contact against official mayun@pku.edu.cn.'),
    ('马郓', 'https://arxiv.org/pdf/2507.00521', 'Exact selected full DBLP WebANNS record; second primary ownership context, no automatic binding.'),
    ('李阿明', 'https://arxiv.org/pdf/2301.05192', 'Exact selected full DBLP High-Accuracy Approximation record; inspect actual Aming Li professional contact and shared Long Wang author block.'),
    ('李阿明', 'https://arxiv.org/pdf/2511.06674', 'Exact selected full DBLP Modeling and Topology Estimation record; second actual primary author contact.'),
    ('王龙', 'https://arxiv.org/pdf/2509.24398', 'Exact selected Long Wang0001 full bibliography record; inspect actual primary Long Wang contact.'),
    ('黄舟', 'https://api.crossref.org/works/10.1038/s42949-026-00438-6', 'Exact existing current work DOI; publisher-deposited literal primary resource discovery only.'),
    ('苏祺', 'https://api.crossref.org/works/10.1609/aaai.v40i46.41286', 'Exact existing current RipAlert DOI; publisher-deposited literal primary resource discovery only.'),
    ('马雷', 'https://api.crossref.org/works/10.1016/j.patter.2026.101520', 'Exact selected current Dendritic nonlinearities DOI; primary public resource discovery only.'),
]
c = W.con('pku')
receipts = []
for person, url, basis in TARGETS:
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(person=person, url=url, basis=basis, stock_result=result)
    if row:
        status, sha, compressed, content_type = row
        raw = zlib.decompress(compressed)
        assert hashlib.sha256(raw).hexdigest() == sha
        dest = ROOT / 'original-sources' / (sha + ('.pdf' if raw.startswith(b'%PDF') else '.raw'))
        if dest.exists():
            assert dest.read_bytes() == raw
        else:
            dest.write_bytes(raw)
        item.update(status=status, sha256=sha, path=str(dest), content_type=content_type)
    receipts.append(item)
    (ROOT / 'original-sources' / 'current-primary-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('CURRENT_PRIMARY', person, url, result[:2] if result else None, flush=True)
c.close()
