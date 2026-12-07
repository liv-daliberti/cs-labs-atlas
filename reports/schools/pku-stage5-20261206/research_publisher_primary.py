"""Follow only literal publisher resources deposited for exact current works."""
import hashlib
import json
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
receipts = []


def capture(person, url, basis):
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(person=person, url=url, basis=basis, stock_result=result)
    body = None
    if row:
        status, sha, compressed, content_type = row
        body = zlib.decompress(compressed)
        assert hashlib.sha256(body).hexdigest() == sha
        dest = ROOT / 'original-sources' / (sha + ('.pdf' if body.startswith(b'%PDF') else '.raw'))
        if dest.exists():
            assert dest.read_bytes() == body
        else:
            dest.write_bytes(body)
        item.update(status=status, sha256=sha, path=str(dest), content_type=content_type)
    receipts.append(item)
    (ROOT / 'original-sources' / 'publisher-primary-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('PUBLISHER_PRIMARY', person, url, result[:2] if result else None, flush=True)
    return body


deposits = [
    ('黄舟', '0930bc045e83cc9d6afb7789675c5852d7d565a3f924ecb59963f31f5c365b5e'),
    ('苏祺', '2a77a50d1d56f786044c39f84453bcde0e459af02d37c530add3d24ae3cfa065'),
    ('马雷', '9c0da31213eb1dfd48d7b6efcd65711780d47b270269171aa41dcafa229ea6b8'),
]
for person, doi in [
    ('刘瑜', '10.5194/essd-18-5329-2026'),
    ('刘瑜', '10.1038/s41597-026-06780-9'),
]:
    raw = capture(person, 'https://api.crossref.org/works/' + doi, 'Exact DOI retained in actual captured current research work; public deposited literal resource lookup only')
    if raw:
        deposits.append((person, hashlib.sha256(raw).hexdigest()))
for person, sha in deposits:
    raw = (ROOT / 'original-sources' / (sha + '.raw')).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha
    message = json.loads(raw)['message']
    urls = [message.get('resource', {}).get('primary', {}).get('URL')]
    urls += [r['URL'] for r in message.get('link', []) if r.get('content-type') == 'application/pdf']
    for url in dict.fromkeys(u for u in urls if u):
        capture(person, url, 'Literal deposited original resource in exact DOI metadata SHA' + sha + '; normal stock access only, no alternative host or challenge bypass')
c.close()
