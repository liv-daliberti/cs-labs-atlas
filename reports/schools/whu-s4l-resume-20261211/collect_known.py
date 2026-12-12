"""Read exact previously discovered WHU roster captures into private storage."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import urllib.parse

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import school_config as SC
import school_web as W

root = P.SCRATCH / 'whu-s4l-resume-20261211'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--resume-database', type=Path)
parser.add_argument('--resume-sha256')
parser.add_argument('--manifest', type=Path)
parser.add_argument('--manifest-sha256')
parser.add_argument('--max-new-captures', type=int, default=20)
parser.add_argument('--discover-official-news', action='store_true')
args = parser.parse_args()
out = root / ('capture-' + os.environ['SLURM_JOB_ID'])
out.mkdir()
private = out / 'captures.sqlite'
original = P.data('school-captures.sqlite', 'whu')
if args.resume_database:
    assert args.resume_database.resolve().is_relative_to(root.resolve())
    assert hashlib.sha256(args.resume_database.read_bytes()).hexdigest() == args.resume_sha256
    original = args.resume_database
with sqlite3.connect(original.resolve().as_uri() + '?mode=ro', uri=True) as a, sqlite3.connect(private) as b:
    a.backup(b)
W.db_path = lambda key: private
db = W.con('whu')
charter = SC.get('whu')
assert any(h['host'] == 'cs.whu.edu.cn' and h['use'] == 'wayback-only' for h in charter['hosts'])
manifest = args.manifest or Path(__file__).with_name('known-captures.json')
if args.manifest:
    assert manifest.resolve().is_relative_to(root.resolve())
    assert hashlib.sha256(manifest.read_bytes()).hexdigest() == args.manifest_sha256
rows = json.loads(manifest.read_text())
assert 0 < len(rows) <= 200 and args.max_new_captures > 0
assert len({(r['timestamp'], r['original']) for r in rows}) == len(rows)
priority = ['20210128080133', '20191211051622', '20220308171643', '20220706223104',
            '20220108012246', '20210419082345', '20190515080533']
rows = sorted(rows, key=lambda r: (priority.index(r['timestamp']) if r['timestamp'] in priority else len(priority), r['timestamp']))
receipts = []
new_captures = 0
stop_reason = 'manifest exhausted'
for row in rows:
    parsed = urllib.parse.urlsplit(row['original'])
    assert parsed.scheme in ('http', 'https')
    if parsed.hostname == 'jszy.whu.edu.cn':
        query = {key.lower(): value for key, value in urllib.parse.parse_qs(parsed.query).items()}
        if parsed.path == '/jssy.jsp':
            assert query == {'urltype': ['tree.TreeTempUrl'], 'wbtreeid': ['1008']}
            assert row['timestamp'] == '20210921145946'
            assert row.get('source_kind') == 'historical_teacher_index'
        else:
            assert parsed.path == '/xyjslb.jsp' and query.get('id') in (['2012'], ['2076'])
        # 2076 is the one actually discovered 2021 pointer. Its historical unit
        # must be read from the original; neither this ID nor today's 2012 CS
        # mapping supplies any faculty-year credit.
    else:
        assert parsed.hostname == 'cs.whu.edu.cn'
    assert row['timestamp'][:4] in ('2019', '2021', '2022')
    assert len(row['timestamp']) == 14 and row['timestamp'].isdigit()
    assert row.get('cdx_query'), 'Only exact retained CDX-discovered URLs may be fetched'
    exact_url = 'https://web.archive.org/web/' + row['timestamp'] + 'id_/' + row['original']
    cached = db.execute('select 1 from captures where capture_url=?', (exact_url,)).fetchone() is not None
    if not cached and new_captures >= args.max_new_captures:
        stop_reason = 'bounded new-capture checkpoint reached before another request'
        print('BOUNDED_CAPTURE_CHECKPOINT', new_captures, flush=True)
        break
    print('EXACT_CAPTURE', row['timestamp'], row['original'], flush=True)
    cap, status, sha, blocks = W.capture(db, row['timestamp'], row['original'], row['original'], 'CS')
    new_captures += not cached
    receipts.append(dict(**row, capture_url=cap, http_status=status, sha256=sha, blocks=len(blocks)))
    (out / 'capture-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('CAPTURE_RESULT', status, sha, len(blocks), flush=True)
    if status in (401, 403, 429, 999):
        stop_reason = 'access refusal'
        print('STOP_ACCESS_REFUSAL', status, flush=True)
        break
news_discovery = None
if args.discover_official_news and receipts and receipts[-1]['http_status'] == 200:
    news_url = 'https://cs.whu.edu.cn/info/1029/1622.htm'
    print('OFFICIAL_NEWS_POINTER_CDX', news_url, flush=True)
    found = W.cdx_rows(db, news_url, frm='2021', to='2026')
    params = dict(url=news_url, **{'from': '2021', 'to': '2026'}, output='json',
                  fl='urlkey,timestamp,original,statuscode,digest,mimetype', limit='30000',
                  filter='statuscode:200', collapse='timestamp:6')
    query = 'https://web.archive.org/cdx/search/cdx?' + urllib.parse.urlencode(params)
    status, body = db.execute('select status,body from cdx where query=?', (query,)).fetchone()
    news_discovery = dict(url=news_url, query=query, response_status=status,
                         body_sha256=hashlib.sha256(body.encode()).hexdigest(), rows=found,
                         source_pointer_only=True, scientific_acceptance=False)
    (out / 'news-discovery.json').write_text(json.dumps(news_discovery, ensure_ascii=False, indent=2) + '\n')
    print('OFFICIAL_NEWS_CDX_RESULT', status, len(found), flush=True)
result = dict(school='whu', snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
              manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
              private_database=str(private), captures=receipts,
              checkpoint_source=str(original.resolve()),
              new_captures=new_captures, stop_reason=stop_reason,
              official_news_discovery=news_discovery,
              canonical_writes=False, scientific_acceptance=False)
(out / 'receipt.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('PRIVATE_CAPTURE_FINISHED', out, flush=True)
