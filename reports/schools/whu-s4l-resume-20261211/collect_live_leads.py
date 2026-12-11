"""Retain three exact public source leads using stock robots-aware school_web."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import urllib.parse
import zlib

from bs4 import BeautifulSoup

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import school_web as W

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source-database', type=Path, required=True)
parser.add_argument('--source-sha256', required=True)
parser.add_argument('--batch', choices=['initial', 'ccf_authority', 'yocsef_canonical'], default='initial')
args = parser.parse_args()
root = P.SCRATCH / 'whu-s4l-resume-20261211'
assert args.source_database.resolve().is_relative_to(root.resolve())
assert hashlib.sha256(args.source_database.read_bytes()).hexdigest() == args.source_sha256
out = root / ('live-leads-' + os.environ['SLURM_JOB_ID'])
out.mkdir()
private = out / 'captures.sqlite'
with sqlite3.connect(args.source_database.resolve().as_uri() + '?mode=ro', uri=True) as a, sqlite3.connect(private) as b:
    a.backup(b)
W.db_path = lambda key: private
db = W.con('whu')
leads = [
    ('organizer_event_report', 'https://www.yocsef.org.cn/YOCSEF/Branches/Wuhan/News/lt/2021-09-27/744664.shtml'),
    ('syndication_authority_lead_only', 'https://news.sina.cn/2021-04-30/detail-ikmyaawc2780581.d.html?vt=4'),
    ('publication_version_question_only', 'https://cjc.ict.ac.cn/online/onlinepaper/hyx-202032575015.pdf'),
]
if args.batch == 'ccf_authority':
    leads = [
        ('official_school_media_authority', 'https://www.whu.edu.cn/yhtd/fk.htm'),
        ('ccf_membership_context', 'https://www.ccf.org.cn/Chapters/Working_Committees/Membership_Chapters/News/2021-09-28/761852.shtml'),
        ('ccf_database_event_context', 'https://tc.ccf.org.cn/tcdb/zjgxxlbg/2021-12-13/751354.shtml'),
    ]
if args.batch == 'yocsef_canonical':
    # The actual retained CCF primary page points to this canonical YOCSEF
    # namespace. The legacy report path is coordinator supplied. This is a
    # locator probe, never a content/year assumption or an access-bar bypass.
    parent_url = 'https://www.ccf.org.cn/Chapters/Working_Committees/Membership_Chapters/News/2021-09-28/761852.shtml'
    status, raw = db.execute('select status,raw_zlib from live where url=?', (parent_url,)).fetchone()
    assert status == 200
    parent = BeautifulSoup(zlib.decompress(raw), 'html.parser')
    assert any(a['href'] == 'https://www.ccf.org.cn/YOCSEF/' and a.get_text(' ', strip=True) == 'YOCSEF' for a in parent.select('a[href]'))
    leads = [('official_canonical_organizer_report', 'https://www.ccf.org.cn/YOCSEF/Branches/Wuhan/News/lt/2021-09-27/744664.shtml')]
receipts = []
for kind, url in leads:
    print('EXACT_LIVE_LEAD', kind, url, flush=True)
    got = W.live(db, url, same_origin=True, min_delay=2)
    receipt = dict(kind=kind, url=url, permitted=got is not None, scientific_acceptance=False)
    receipts.append(receipt)
    if got is not None:
        status, sha, blocks = got
        receipt.update(status=status, sha256=sha, blocks=len(blocks))
        fetched_at, raw, ct = db.execute('select fetched_at,raw_zlib,content_type from live where url=?', (url,)).fetchone()
        receipt.update(fetched_at=fetched_at, content_type=ct)
        if raw and sha:
            body = zlib.decompress(raw)
            assert hashlib.sha256(body).hexdigest() == sha
            suffix = '.pdf' if body.startswith(b'%PDF-') else '.raw'
            original = out / (sha + suffix)
            original.write_bytes(body)
            receipt['source_file'] = str(original)
            if status == 200 and suffix != '.pdf':
                soup = BeautifulSoup(body, 'html.parser')
                receipt['title'] = soup.title.get_text(' ', strip=True) if soup.title else ''
                text = ' '.join(soup.get_text(' ', strip=True).split())
                (out / (sha + '.txt')).write_text(text + '\n')
                links = []
                for anchor in soup.select('a[href]'):
                    target = urllib.parse.urljoin(url, anchor['href'])
                    host = (urllib.parse.urlsplit(target).hostname or '').lower()
                    if host == 'whu.edu.cn' or host.endswith('.whu.edu.cn'):
                        links.append(dict(url=target, quote=anchor.get_text(' ', strip=True)))
                receipt['institutional_links'] = links
                receipt['official_source_links'] = [
                    dict(url=urllib.parse.urljoin(url, anchor['href']), quote=anchor.get_text(' ', strip=True))
                    for anchor in soup.select('a[href]')
                    if (urllib.parse.urlsplit(urllib.parse.urljoin(url, anchor['href'])).hostname or '').lower()
                    in ('yocsef.org.cn', 'www.yocsef.org.cn', 'www.ccf.org.cn', 'tc.ccf.org.cn', 'weibo.com', 'www.weibo.com')
                ]
                receipt['metadata'] = [dict(tag.attrs) for tag in soup.select('meta[name],meta[property]')]
    (out / 'checkpoint.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('LIVE_LEAD_RESULT', receipt.get('status', 'robots_or_host_disallowed'), receipt.get('sha256'), flush=True)
    if kind == 'ccf_membership_context' and got is not None and receipt.get('status') in (404, -1):
        # The coordinator supplied this alternate only for an ordinary missing
        # page/transport failure after the host policy allowed the first path.
        # Refusals, challenges or an unreadable/disallowing robots file never
        # trigger another path on that host.
        leads.append(('ccf_membership_alternate_after_ordinary_error', 'https://www.ccf.org.cn/Membership/Individual_member/Updates/2021-09-28/744711.shtml'))
(out / 'receipt.json').write_text(json.dumps(dict(school='whu', snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
    private_database=str(private), source_checkpoint=str(args.source_database), source_sha256=args.source_sha256,
    receipts=receipts, archive_requests=False, canonical_writes=False, scientific_acceptance=False,
    limits='Exact leads only. Robots/refusals honored by stock client, redirects not followed. No calendar credit from current bios, publication metadata or source labels alone.'), ensure_ascii=False, indent=2) + '\n')
print('LIVE_LEADS_FINISHED', out, flush=True)
