"""Preserve exact original DBLP XML records for the fourteen reviewed identities.

Run with python -I; stream text without XML entity resolution or network access.
"""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--dump', type=Path, required=True)
p.add_argument('--targets', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
rows = json.loads(a.targets.read_text())
want = {key for row in rows for key in row['keys']}
assert not a.out.exists()
a.out.mkdir()
pattern = re.compile(r'<(article|inproceedings|proceedings|book|incollection|phdthesis|mastersthesis|www|data) ([^>]*?)key="([^"]+)"[^>]*>(.*?)</\1>', re.S)
receipts = {}
tail = ''
with gzip.open(a.dump, 'rt', encoding='utf-8', errors='strict') as source:
    while True:
        chunk = source.read(8 << 20)
        buf, end = tail + chunk, 0
        for m in pattern.finditer(buf):
            end = m.end()
            key = m.group(3)
            if key not in want:
                continue
            assert key not in receipts
            body = m.group(4).encode()
            sha = hashlib.sha256(body).hexdigest()
            target = a.out / (sha + '.txt')
            target.write_bytes(body)
            receipts[key] = dict(key=key, type=m.group(1), body_sha256=sha, body_path=str(target),
                                 complete_xml_sha256=hashlib.sha256(m.group(0).encode()).hexdigest())
        tail = buf[end:]
        if not chunk:
            break
assert set(receipts) == want, sorted(want - set(receipts))
(a.out / 'receipt.json').write_text(json.dumps(dict(dump=str(a.dump), targets_sha256=hashlib.sha256(a.targets.read_bytes()).hexdigest(), records=receipts), indent=2) + '\n')
print('Preserved', len(receipts), 'exact original XML record bodies.')
