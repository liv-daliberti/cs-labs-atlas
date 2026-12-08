"""Recover two literal primary Zhang publisher archive URLs; challenged origin is never requested."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import time
import gzip
import subprocess
from bs4 import BeautifulSoup

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P

out = P.SCRATCH / 'whu-stage5-close-20261208' / 'home-reviewer-extra-four'
out.mkdir(exist_ok=True)
originals = out / 'zhang-publisher-originals'
originals.mkdir(exist_ok=True)
database = out / 'zhang-publisher-archive.sqlite'
if not database.exists():
    shutil.copy2(P.data('school-captures.sqlite', 'whu'), database)
W.wb.db_path = lambda school: str(database)
c = W.wb.db('whu')
queue = [('张晋东', 'https://ch.whu.edu.cn/article/id/5059'), ('张晋东', 'https://ch.whu.edu.cn/cn/article/pdf/preview/5059.pdf')]
results_file, checks_file = out / 'zhang-publisher-sources.json', out / 'zhang-publisher-checks.json'
results = json.loads(results_file.read_text()) if results_file.exists() else []
checks = json.loads(checks_file.read_text()) if checks_file.exists() else []
finished = {r['url'] for r in checks if r.get('completed')}
for person, url in queue:
    if url in finished:
        continue
    ht = W.wb._host_throttle()
    if ht and ht.cooldown_left('web.archive.org') > 0:
        raise SystemExit('Shared archive cooldown active; checkpoint retained, no request sent.')
    rows = W.cdx_rows(c, url, frm='2000', to='2026', collapse='timestamp:4')
    last = c.execute('select status from cdx order by fetched_at desc limit 1').fetchone()
    check = dict(person=person, url=url, cdx_rows=len(rows), status=last[0] if last else None, completed=False)
    checks.append(check)
    checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
    print('ZHANG_PUBLISHER_CDX', person, url, len(rows), check['status'], flush=True)
    if check['status'] in (401, 403, 429, 999):
        raise SystemExit('Archive access refusal; no retry or alternate route.')
    if rows:
        row = min(rows, key=lambda r: r['timestamp'])
        cap, status, sha, _ = W.capture(c, row['timestamp'], row['original'], url, 'CS')
        check.update(capture_url=cap, capture_status=status)
        print('ZHANG_PUBLISHER_CAPTURE', person, status, cap, flush=True)
        if status in (401, 403, 429, 999):
            checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
            raise SystemExit('Archive access refusal; no retry or alternate route.')
        if status == 200:
            raw = W.body(c.execute('select raw_zlib from captures where capture_url=?', (cap,)).fetchone()[0])
            assert hashlib.sha256(raw).hexdigest() == sha
            dest = originals / sha
            dest.write_bytes(raw)
            decoded = gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
            is_pdf = decoded.startswith(b'%PDF')
            if is_pdf:
                decoded_path = originals / (sha + '.decoded.pdf')
                decoded_path.write_bytes(decoded)
                text = ' '.join(subprocess.run(['pdftotext', '-raw', str(decoded_path), '-'], capture_output=True, text=True, check=True).stdout.split())
            else:
                soup = BeautifulSoup(decoded, 'html.parser')
                for tag in soup(['script', 'style', 'noscript']):
                    tag.decompose()
                text = ' '.join(soup.get_text(' ', strip=True).split())
            if any(x in text for x in ('安全验证', 'Verify you are human', 'Security Verification')):
                raise SystemExit('Challenge received; no retry or alternate route.')
            dest = originals / sha
            dest.write_bytes(raw)
            results.append(dict(person=person, url=cap, original_url=row['original'], observed=row['timestamp'], status=status,
                                sha256=sha, source_file=str(dest), text=text, pdf=is_pdf, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
                                captured_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
            results_file.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
    check['completed'] = True
    checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
c.close()
print('ZHANG_PUBLISHER_ARCHIVE_FINISHED', len(results), flush=True)
