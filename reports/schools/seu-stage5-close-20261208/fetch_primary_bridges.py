"""Retain four exact primary leads using the unchanged project fetch policy."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import zlib

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
import school_web as SW

out = P.SCRATCH / 'seu-stage5-close-20261208' / 'root' / 'primary-bridges'
out.mkdir(exist_ok=True)
private = out / 'captures.sqlite'
if not private.exists():
    with sqlite3.connect(P.data('school-captures.sqlite', 'seu').resolve().as_uri() + '?mode=ro', uri=True) as original, sqlite3.connect(private) as target:
        original.backup(target)
SW.db_path = lambda school: private
leads = [
    ('Chau Vincent', 'https://cse.seu.edu.cn/2021/0318/c23024a364637/page.htm'),
    ('蒋嶷川-English-faculty', 'https://cs.seu.edu.cn/csen/67392/list.htm'),
    ('蒋嶷川-primary-PDF', 'https://cse.seu.edu.cn/_upload/article/files/8d/fb/37e62b7d4b759bc1220418a87143/a92cb459-2cdb-489c-98fa-f0e542119b1b.pdf'),
    ('邢方圆-primary-publication', 'https://www.ejournal.org.cn/cn/article/doi/10.12263/DZXB.20250228'),
]
receipts = []
with SW.con('seu') as db:
    for person, url in leads:
        result = SW.live(db, url, same_origin=True, min_delay=3)
        receipt = dict(person=person, url=url, result=result[0] if result else 'stock_policy_blocked')
        row = db.execute('SELECT status,sha256,raw_zlib,content_type,fetched_at FROM live WHERE url=?', (url,)).fetchone()
        if row and row[2]:
            body = zlib.decompress(row[2])
            sha = hashlib.sha256(body).hexdigest()
            assert sha == row[1]
            path = out / sha
            path.write_bytes(body)
            receipt.update(status=row[0], sha256=sha, original=str(path), content_type=row[3], observed=row[4])
        receipts.append(receipt)
        (out / 'receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(receipt, ensure_ascii=False), flush=True)
