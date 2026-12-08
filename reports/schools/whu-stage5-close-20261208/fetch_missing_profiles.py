"""Collect exact retained WHU profile links for eleven unresolved cases; no identity decisions."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import time
from urllib.parse import urljoin

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
from bs4 import BeautifulSoup

out = P.SCRATCH / 'whu-stage5-close-20261208'
out.mkdir(exist_ok=True)
originals = out / 'profile-source-bytes'
originals.mkdir(exist_ok=True)
database = out / 'missing-profiles.sqlite'
if not database.exists():
    shutil.copy2(P.data('school-captures.sqlite', 'whu'), database)
W.wb.db_path = lambda school: str(database)
c = W.wb.db('whu')
source_names = json.loads(P.data('census-name-aliases.json', 'whu').read_text())['source_names']
names = ['唐学兵', '姚爱国', '宁闽南', '杨运伟', '杭小庆', '殷朴', '汪同庆', '罗云芳', '肖忠付', '薛超英', '麦永浩']
results_file = out / 'missing-profile-sources.json'
results = json.loads(results_file.read_text()) if results_file.exists() else []
checks_file = out / 'missing-profile-checks.json'
checks = json.loads(checks_file.read_text()) if checks_file.exists() else []
finished = {r['url'] for r in checks if r.get('completed')}
for name in names:
    entries = [r for r in source_names if r.get('canonical_name') == name]
    paths = []
    for entry in entries:
        for p in reversed(entry.get('identity_basis', {}).get('profiles', [])):
            profile = p['profile']
            base = 'http://cs.whu.edu.cn/szdw/zrjs.htm' if profile.startswith('../') else 'http://cs.whu.edu.cn/plus/list.php?tid=36' if profile.startswith('view.php') else 'http://cs.whu.edu.cn/'
            url = urljoin(base, profile)
            if url not in paths:
                paths.append(url)
    for url in paths[:2]:
        if url in finished:
            continue
        ht = W.wb._host_throttle()
        left = ht.cooldown_left('web.archive.org') if ht else 0
        if left > 0:
            raise SystemExit('Shared archive cooldown active; checkpoint retained, no new request sent.')
        rows = W.cdx_rows(c, url, frm='2016', to='2026', collapse='timestamp:4')
        last = c.execute('select status from cdx order by fetched_at desc limit 1').fetchone()
        check = dict(person=name, url=url, cdx_rows=len(rows), status=last[0] if last else None, completed=False)
        checks.append(check)
        checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
        print('CDX', name, url, len(rows), check['status'], flush=True)
        if check['status'] in (401, 403, 429, 999):
            raise SystemExit('Archive access refusal; no retry or alternate route.')
        if rows:
            row = max(rows, key=lambda r: r['timestamp'])
            cap, status, sha, _ = W.capture(c, row['timestamp'], row['original'], url, 'CS')
            check.update(capture_url=cap, capture_status=status)
            print('CAPTURE', name, status, cap, flush=True)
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
                results.append(dict(person=name, url=cap, original_url=row['original'], observed=row['timestamp'],
                                    status=status, sha256=sha, source_file=str(dest), text=text,
                                    captured_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
                results_file.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
        check['completed'] = True
        checks_file.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
c.close()
print('MISSING_PROFILE_CAPTURE_FINISHED', len(results), flush=True)
