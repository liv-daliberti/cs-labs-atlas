"""Capture bounded original publication evidence under ordinary school-web policy."""
import hashlib
import json
from pathlib import Path
import zlib
import atlas_paths as P
import school_web as W

root = P.SCRATCH / 'ntu-stage5-finish-20261208'
originals = root / 'final-five-originals'
originals.mkdir(exist_ok=True)
W.db_path = lambda key: root / 'final-five-captures.sqlite'
db = W.con('ntu')
urls = [
    'https://content.scirp.org/pdf/jcc_2017122808431255.pdf',
    'https://content.scirp.org/pdf/jcc_2018122515455587.pdf',
    'https://api.crossref.org/works/10.21203/rs.3.rs-9465022/v1',
]
rows = []
for url in urls:
    try:
        allowed, delay = W.robots_ok(db, url)
        item = dict(url=url, robots_allowed=allowed, crawl_delay=delay)
        if allowed:
            result = W.live(db, url)
            record = db.execute('select fetched_at,http_status,sha256,raw_zlib from live where url=?', (url,)).fetchone()
            if record:
                raw = zlib.decompress(record[3]) if record[3] else b''
                checksum = hashlib.sha256(raw).hexdigest()
                assert checksum == record[2]
                target = originals / (checksum + ('.pdf' if raw.startswith(b'%PDF') else '.json'))
                target.write_bytes(raw)
                item.update(status=record[1], fetched_at=record[0], sha256=checksum, artifact=str(target), bytes=len(raw))
            else:
                item['result'] = str(result)
        else:
            item['withheld'] = 'Ordinary robots policy or unavailable policy; not negative identity evidence.'
    except Exception as exc:
        item = dict(url=url, error=str(exc))
    rows.append(item)
    (root / 'final-five-capture-receipt.json').write_text(json.dumps(rows, indent=1) + '\n')
    print(json.dumps(item), flush=True)
