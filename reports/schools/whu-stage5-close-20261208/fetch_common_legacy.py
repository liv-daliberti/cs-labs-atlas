"""Recover earliest snapshots of literal WHU Han profile links for four source reviews; no decisions."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import time
from bs4 import BeautifulSoup

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P

out = P.SCRATCH / 'whu-stage5-close-20261208' / 'home-reviewer-extra-four'
out.mkdir(exist_ok=True)
originals = out / 'legacy-originals'
originals.mkdir(exist_ok=True)
database = out / 'legacy-profiles.sqlite'
if not database.exists():
    shutil.copy2(P.data('school-captures.sqlite', 'whu'), database)
W.wb.db_path = lambda school: str(database)
c = W.wb.db('whu')
queue = [
    ('李晖', 'http://cs.whu.edu.cn/plus/view.php?aid=1698'),
    ('李晖', 'http://cs.whu.edu.cn/teacherinfo.aspx?id=324'),
    ('李艳', 'http://cs.whu.edu.cn/plus/view.php?aid=1697'),
    ('李艳', 'http://cs.whu.edu.cn/teacherinfo.aspx?id=328'),
    ('怀念', 'http://cs.whu.edu.cn/teacherinfo.aspx?id=344'),
]
results_file, checks_file = out / 'legacy-profile-sources.json', out / 'legacy-profile-checks.json'
results = json.loads(results_file.read_text()) if results_file.exists() else []
checks = json.loads(checks_file.read_text()) if checks_file.exists() else []
finished = {r['url'] for r in checks if r.get('completed')}
for person, url in queue:
    if url in finished:
        continue
    ht = W.wb._host_throttle()
    if ht and ht.cooldown_left('web.archive.org') > 0:
        raise SystemExit('Shared archive cooldown active; checkpoint retained, no request sent.')
    rows = W.cdx_rows(c, url, frm='2016', to='2026', collapse='timestamp:4')
    last = c.execute('select status from cdx order by fetched_at desc limit 1').fetchone()
    check = dict(person=person, url=url, cdx_rows=len(rows), status=last[0] if last else None, completed=False)
    checks.append(check)
    checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
    print('LEGACY_CDX', person, url, len(rows), check['status'], flush=True)
    if check['status'] in (401, 403, 429, 999):
        raise SystemExit('Archive access refusal; no retry or alternate route.')
    if rows:
        row = min(rows, key=lambda r: r['timestamp'])
        cap, status, sha, _ = W.capture(c, row['timestamp'], row['original'], url, 'CS')
        check.update(capture_url=cap, capture_status=status)
        print('LEGACY_CAPTURE', person, status, cap, flush=True)
        if status in (401, 403, 429, 999):
            checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
            raise SystemExit('Archive access refusal; no retry or alternate route.')
        if status == 200:
            raw = W.body(c.execute('select raw_zlib from captures where capture_url=?', (cap,)).fetchone()[0])
            assert hashlib.sha256(raw).hexdigest() == sha
            soup = BeautifulSoup(raw, 'html.parser')
            for tag in soup(['script', 'style', 'noscript']):
                tag.decompose()
            text = ' '.join(soup.get_text(' ', strip=True).split())
            if any(x in text for x in ('安全验证', 'Verify you are human', 'Security Verification')):
                raise SystemExit('Challenge received; no retry or alternate route.')
            dest = originals / sha
            dest.write_bytes(raw)
            results.append(dict(person=person, url=cap, original_url=row['original'], observed=row['timestamp'], status=status,
                                sha256=sha, source_file=str(dest), text=text, code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
                                captured_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
            results_file.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
    check['completed'] = True
    checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
c.close()
print('COMMON_LEGACY_CAPTURE_FINISHED', len(results), flush=True)
