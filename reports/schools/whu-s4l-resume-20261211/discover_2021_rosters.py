"""Preserve one bounded 2021 CDX prefix query in a private WHU checkpoint."""
import argparse
import gzip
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


def main(args):
    root = P.SCRATCH / 'whu-s4l-resume-20261211'
    source = args.source_database.resolve()
    assert source.is_relative_to(root.resolve())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == args.source_sha256
    out = root / ('discovery-' + os.environ['SLURM_JOB_ID'])
    out.mkdir()
    private = out / 'captures.sqlite'
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as a, sqlite3.connect(private) as b:
        a.backup(b)
    W.db_path = lambda key: private
    db = W.con('whu')
    # This is the exact institution-owned roster path already named by original
    # source links. Prefix matching includes differently ordered/encoded query
    # parameters, which exact rank-specific CDX queries may not discover.
    url = 'http://cs.whu.edu.cn/teacher.aspx'
    primary_parent = None
    exact = False
    frm, to = '2021', '2021'
    if args.kind == 'historical_profiles':
        parent_sha = 'ffa136ce7749b02e85d4e16319e8b4a807a4644175e3c84591f062dddbe87742'
        row = db.execute('select capture_url,wayback_timestamp,http_status,raw_zlib from captures where sha256=?',
                         (parent_sha,)).fetchone()
        assert row and row[1] == '20210128080133' and row[2] == 200
        body = zlib.decompress(row[3])
        assert hashlib.sha256(body).hexdigest() == parent_sha
        html = gzip.decompress(body) if body.startswith(b'\x1f\x8b') else body
        soup = BeautifulSoup(html, 'html.parser')
        anchor = next(a for a in soup.select('a[href]')
                      if a.get_text(' ', strip=True) == '何发智' and a['href'] == 'teacherinfo.aspx?id=244')
        url = 'http://cs.whu.edu.cn/teacherinfo.aspx'
        primary_parent = dict(capture_url=row[0], sha256=parent_sha, observed=row[1],
                              literal_anchor=anchor.get_text(' ', strip=True), href=anchor['href'],
                              discovery_only=True)
    if args.kind == 'historical_cs_directory':
        parent_sha = '5b77a961400ac2e10f626f6e9ad87ac4e35fe119bf6de9c80a782274a324289f'
        row = db.execute('select capture_url,wayback_timestamp,http_status,raw_zlib from captures where sha256=?',
                         (parent_sha,)).fetchone()
        assert row and row[1] == '20210614093346' and row[2] == 200
        body = zlib.decompress(row[3])
        assert hashlib.sha256(body).hexdigest() == parent_sha
        html = gzip.decompress(body) if body.startswith(b'\x1f\x8b') else body
        soup = BeautifulSoup(html, 'html.parser')
        anchors = [a for a in soup.select('a[href]') if a.get_text(' ', strip=True) in ('教师队伍', '教师查询')]
        assert {(a.get_text(' ', strip=True), a['href']) for a in anchors} == {
            ('教师队伍', '/jiaoshi_list.aspx?category_id=56'),
            ('教师查询', '/jiaoshi_list.aspx?category_id=85')}
        url = 'http://cs.whu.edu.cn/jiaoshi_list.aspx'
        parent_file = out / (parent_sha + '.raw')
        parent_file.write_bytes(body)
        primary_parent = dict(source_file=str(parent_file), sha256=parent_sha,
                              capture_url=row[0], observed=row[1],
                              literal_anchors=[dict(quote=a.get_text(' ', strip=True), href=a['href']) for a in anchors],
                              discovery_only=True)
    if args.kind == 'historical_teacher_index':
        parent_file = root / '02aa04fe8f2ab6cbd1f428110c0d92952c644e5db634a7e3b4417b7407798349.raw'
        assert hashlib.sha256(parent_file.read_bytes()).hexdigest() == parent_file.stem
        soup = BeautifulSoup(parent_file.read_bytes(), 'html.parser')
        anchor = next(a for a in soup.select('a[href]') if a.get_text(' ', strip=True) == '教师索引')
        target = urllib.parse.urljoin('http://jszy.whu.edu.cn/', anchor['href'])
        parsed = urllib.parse.urlsplit(target)
        assert parsed.path == '/jssy.jsp'
        url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, '', ''))
        frm, to = '2019', '2021'
        primary_parent = dict(source_file=str(parent_file), sha256=parent_file.stem,
                              observed='20210615202904', source_url='http://jszy.whu.edu.cn/xyjslb.jsp?urltype=tsites.CollegeTeacherList&wbtreeid=1006&st=0&id=2076&lang=zh_CN',
                              literal_anchor='教师索引', href=anchor['href'], discovery_only=True)
    if args.kind == 'database_course_team':
        url = 'https://db.whu.edu.cn/e8_af_be_e7_a8_8b_e7_bb_84_e6_88_90_e5_91_98.html'
        exact = True
        primary_parent = dict(url=url, provenance='Exact official database-course team URL independently inspected by root; current page names 曾慧/李文海/王黎维 as associate professors. A lead only, with no historical calendar credit.')
    if args.kind == 'faculty_portal':
        parent_db = P.data('school-captures.sqlite', 'whu', root=P.SCRATCH / 'top25-labs-20261107', layout='split')
        parent_sha = '7f774d70914b97444b625626ae4eebb1a1c7384446b5e744ae90395d50fe3fa4'
        with sqlite3.connect(parent_db.resolve().as_uri() + '?mode=ro', uri=True) as parent:
            parent_url, fetched_at, status, raw = parent.execute(
                'select url,fetched_at,status,raw_zlib from live where sha256=?', (parent_sha,)).fetchone()
        body = zlib.decompress(raw)
        assert status == 200 and hashlib.sha256(body).hexdigest() == parent_sha
        soup = BeautifulSoup(body, 'html.parser')
        title = soup.title.get_text(' ', strip=True)
        assert title == '计算机学院教师列表-武汉大学教师主页中文综合门户'
        parsed = urllib.parse.urlsplit(parent_url)
        assert parsed.hostname == 'jszy.whu.edu.cn' and parsed.path == '/xyjslb.jsp'
        assert urllib.parse.parse_qs(parsed.query)['id'] == ['2012']
        parent_file = out / (parent_sha + '.raw')
        parent_file.write_bytes(body)
        primary_parent = dict(url=parent_url, source_db=str(parent_db), sha256=parent_sha,
                              fetched_at=fetched_at, subject_title=title, source_file=str(parent_file))
        url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, '', ''))
    print('BOUNDED_CDX', url, frm + '..' + to, 'exact=' + str(exact), flush=True)
    rows = W.cdx_rows(db, url, exact=exact, frm=frm, to=to)
    relevant = rows
    if args.kind == 'faculty_portal':
        relevant = [row for row in rows if urllib.parse.parse_qs(
            urllib.parse.urlsplit(row['original']).query).get('id') == ['2012']]
    result = dict(school='whu', source_checkpoint=str(source), source_sha256=args.source_sha256,
                  snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], private_database=str(private),
                  query=dict(url=url, exact=exact, frm=frm, to=to),
                  source_kind=args.kind, primary_parent=primary_parent,
                  rows=rows, count=len(rows), relevant_rows=relevant, relevant_count=len(relevant),
                  response_may_be_truncated=len(rows) >= 30000,
                  canonical_writes=False, scientific_acceptance=False,
                  limitations='Discovery only. Every proposed appointment still requires original body, actual date and independent review.')
    (out / 'receipt.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print('PRIVATE_DISCOVERY_FINISHED', out, len(rows), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-database', type=Path, required=True)
    parser.add_argument('--source-sha256', required=True)
    parser.add_argument('--kind', choices=['legacy_roster', 'faculty_portal', 'database_course_team', 'historical_teacher_index', 'historical_cs_directory', 'historical_profiles'], default='legacy_roster')
    main(parser.parse_args())
