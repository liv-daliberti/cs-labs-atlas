"""Capture exact person links from retained English directories; name matching remains discovery only."""
import hashlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import re
import shutil

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
import atlas_paths as P
from bs4 import BeautifulSoup
from pypinyin import pinyin, Style

out = P.SCRATCH / 'whu-stage5-close-20261208'
directories = json.loads((out / 'english-directory-sources.json').read_text())
index = json.loads((out / 'retained-inventory.json').read_text())
fold = lambda s: re.sub('[^a-z]', '', s.lower())
forms = {}
for name in index:
    variants = list(itertools.product(*pinyin(name, style=Style.NORMAL, heteronym=True)))
    forms[name] = {''.join(p).lower() for p in variants} | {''.join(p[1:] + p[:1]).lower() for p in variants}
queue = {}
for directory in directories:
    for link in directory['links']:
        if '/en/Faculty/' not in link['url']:
            continue
        people = [n for n in forms if fold(link['text']) in forms[n]]
        if not people:
            continue
        queue.setdefault(link['url'], dict(people=people, source_latin_name=link['text'], directory_url=directory['url'], directory_sha256=directory['sha256']))
(out / 'english-person-discovery-queue.json').write_text(json.dumps(queue, ensure_ascii=False, indent=2) + '\n')
database = out / 'english-person-profiles.sqlite'
if not database.exists():
    shutil.copy2(P.data('school-captures.sqlite', 'whu'), database)
W.wb.db_path = lambda school: str(database)
c = W.wb.db('whu')
resultfile, checkfile = out / 'english-person-sources.json', out / 'english-person-checks.json'
results = json.loads(resultfile.read_text()) if resultfile.exists() else []
checks = json.loads(checkfile.read_text()) if checkfile.exists() else []
finished = {x['url'] for x in checks if x.get('completed')}
folder = out / 'english-person-originals'
folder.mkdir(exist_ok=True)
for url, target in queue.items():
    if url in finished:
        continue
    ht = W.wb._host_throttle()
    if ht and ht.cooldown_left('web.archive.org') > 0:
        raise SystemExit('Shared archive cooldown active; no request sent.')
    rows = W.cdx_rows(c, url, frm='2016', to='2026', collapse='timestamp:4')
    last = c.execute('select status from cdx order by fetched_at desc limit 1').fetchone()
    check = dict(target, url=url, rows=len(rows), status=last[0] if last else None, completed=False)
    checks.append(check)
    checkfile.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
    print('PERSON_CDX', target['source_latin_name'], len(rows), check['status'], flush=True)
    if check['status'] in (401, 403, 429, 999):
        raise SystemExit('Archive access refusal; no retry or alternate route.')
    if rows:
        row = min(rows, key=lambda r: r['timestamp'])
        cap, status, sha, _ = W.capture(c, row['timestamp'], row['original'], url, 'CS')
        check.update(capture_url=cap, capture_status=status)
        print('PERSON_CAPTURE', target['source_latin_name'], status, flush=True)
        if status in (401, 403, 429, 999):
            checkfile.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
            raise SystemExit('Archive access refusal; no retry or alternate route.')
        if status == 200:
            raw = W.body(c.execute('select raw_zlib from captures where capture_url=?', (cap,)).fetchone()[0])
            assert hashlib.sha256(raw).hexdigest() == sha
            soup = BeautifulSoup(raw, 'html.parser')
            for tag in soup(['script', 'style', 'noscript']):
                tag.decompose()
            text = ' '.join(soup.get_text(' ', strip=True).split())
            if any(s in text for s in ('安全验证', 'Verify you are human', 'Security Verification')):
                raise SystemExit('Challenge received; no retry or alternate route.')
            dest = folder / sha
            dest.write_bytes(raw)
            results.append(dict(target, url=cap, original_url=row['original'], status=status, sha256=sha,
                                source_file=str(dest), text=text, observed=row['timestamp'], discovery_only=True))
            resultfile.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
    check['completed'] = True
    checkfile.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n')
c.close()
print('ENGLISH_PERSON_CAPTURE_FINISHED', len(results), 'of', len(queue), flush=True)
