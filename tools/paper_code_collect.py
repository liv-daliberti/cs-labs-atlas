"""Resumable first-pass code discovery for every admitted paper in every school.

inventory writes the campaign's full school/lab/paper scope. scan reads local
paper copies; verify follows discovered repository links with school_web policy.
A local scan or unsuccessful verification never completes a negative search.
Unresolved papers retain paper/GitHub/web research URLs in the durable queue.
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import sys
import tempfile
import re
import sqlite3
import subprocess
import time
import unicodedata
import zlib
from pathlib import Path
from urllib.parse import urlsplit, quote

from bs4 import BeautifulSoup
from lxml import etree as ET
import atlas_paths as P
import copy_quality as CQ
import lab_paper_copies as LC
import paper_code as C
import school_config as S
import school_hosts
import school_web as W

CAMPAIGN = 'paper-code-all-20261210'
REPO = re.compile(r'https?://(?:www\.)?(?:github\.com|gitlab\.com|bitbucket\.org|codeberg\.org)/[\w.~-]+/[\w.~-]+', re.I)
CODE = re.compile(r'\b(?:our\s+(?:source\s+)?code|code\s+(?:is\s+)?(?:available|released)|source\s+code|implementation|software)\b', re.I)
SOURCE = re.compile(r'\.(?:py|cpp|cc|c|h|cu|jl|rs|java|m|r|ipynb|lua|sh)(?:["<\s]|$)', re.I)


def normal(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value or '').casefold() if c.isalnum())


def root():
    return P.SCRATCH / CAMPAIGN


def workdir(school):
    return P.school_part(school, 'work') / 'paper-code-collection'


def connection(school):
    path = workdir(school)
    path.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path / 'queue.sqlite', timeout=30)
    db.executescript('''
      create table if not exists papers (
        paper text primary key, fingerprint text not null, payload text not null,
        active integer not null, scan_state text not null default 'queued',
        scan_note text, verify_state text not null default 'queued', updated_at text);
      create table if not exists candidates (
        paper text not null, fingerprint text not null, url text not null,
        source_url text, source_sha256 text, quote text, code_statement integer not null,
        state text not null default 'queued', note text,
        primary key(paper, fingerprint, url));
      create table if not exists sources (sha256 text primary key, raw_zlib blob not null);
      create table if not exists extractions (signature text primary key, text_zlib blob not null);
    ''')
    return db


def sync(db, papers):
    with db:
        db.execute('update papers set active=0')
        for paper in papers.values():
            old = db.execute('select fingerprint from papers where paper=?', (paper['paper'],)).fetchone()
            if old and old[0] != paper['fingerprint']:
                db.execute('delete from papers where paper=?', (paper['paper'],))
            db.execute('''insert into papers(paper,fingerprint,payload,active,updated_at) values(?,?,?,1,?)
              on conflict(paper) do update set payload=excluded.payload, active=1''',
                       (paper['paper'], paper['fingerprint'], json.dumps(paper, ensure_ascii=False), C.now()))


def save_source(db, raw):
    sha = hashlib.sha256(raw).hexdigest()
    db.execute('insert or ignore into sources values(?,?)', (sha, zlib.compress(raw)))
    return sha


def find_links(text):
    """Only discovery candidates: bibliography URLs and framework links stay unconfirmed."""
    result = {}
    for match in REPO.finditer(text):
        url = match[0].rstrip('.,;')
        if url.lower().endswith('.git'):
            url = url[:-4]
        parts = urlsplit(url)
        if parts.path.split('/')[1].lower() in {'search', 'topics', 'collections', 'features', 'settings', 'orgs'}:
            continue
        excerpt = text[max(0, match.start()-250):min(len(text), match.end()+250)]
        item = dict(url=url, quote=excerpt, code_statement=bool(CODE.search(excerpt)))
        if url not in result or item['code_statement']:
            result[url] = item
    return list(result.values())


def put_candidates(db, paper, text, source_url):
    links = find_links(text)
    if not links:
        return 0
    sha = save_source(db, text.encode('utf-8'))
    for item in links:
        db.execute('''insert or ignore into candidates
          (paper,fingerprint,url,source_url,source_sha256,quote,code_statement) values(?,?,?,?,?,?,?)''',
                   (paper['paper'], paper['fingerprint'], item['url'], source_url, sha,
                    item['quote'], item['code_statement']))
    return len(links)


def catalog_index(db):
    statuses, dois = {}, {}
    try:
        aliases = dict(db.execute('select alias_id,canonical_id from work_alias'))
    except sqlite3.OperationalError:
        aliases = {}
    for wid, doi, status, identity in LC.chunks(db, 'id,doi,status,identity_check'):
        if status == 'downloaded' and identity == LC.PENDING:
            status = 'identity_unconfirmed'
        canonical = aliases.get(wid, wid)
        if statuses.get(canonical) not in LC.LOCAL:
            statuses[canonical] = status
        if doi and (status in LC.LOCAL or LC.ndoi(doi) not in dois):
            dois[LC.ndoi(doi)] = canonical
    return statuses, dois, aliases


def local_id(school, paper, statuses, dois, aliases):
    ids = [paper.get('work'), f"{school}_oa_{(paper.get('oa') or '').rsplit('/', 1)[-1]}",
           dois.get(LC.ndoi(paper.get('doi')))]
    return next((aliases.get(i, i) for i in ids if statuses.get(aliases.get(i, i)) in LC.LOCAL), None)


def read_local(db, cache, school, wid):
    cols = ('id', 'status', 'file_path', 'sha256', 'byte_count', 'download_url', 'identity_check')
    row = db.execute('select '+','.join(cols)+' from works where id=?', (wid,)).fetchone()
    if not row:
        return None, None, 'no local catalogue record'
    work = dict(zip(cols, row))
    asset_cols = ('kind', 'path', 'sha256', 'bytes', 'identity_check', 'url', 'version', 'license')
    try:
        assets = [dict(zip(asset_cols, r)) for r in db.execute(
            'select '+','.join(asset_cols)+' from assets where work_id=?', (wid,)).fetchall()]
    except sqlite3.OperationalError:
        assets = []
    asset, quality = CQ.catalog_copy(P.store(school), work, assets)
    if not asset:
        return None, None, 'copy quality: '+str(quality.get('reason'))
    path = (P.store(school) / asset['path']).resolve()
    if not path.is_relative_to(P.store(school).resolve()):
        return None, None, 'missing file or path outside paper store'
    if not path.is_file():
        import paper_objects as PO  # offloaded to Hugging Face (owner 2026-12-18): read a fetched node-local copy
        try:
            path = PO.resolve(path)
        except OSError:
            return None, None, 'missing file or path outside paper store'
    st = path.stat()
    signature = C.digest([str(path), st.st_size, st.st_mtime_ns, asset['sha256']])
    saved = cache.execute('select text_zlib from extractions where signature=?', (signature,)).fetchone()
    if saved:
        return zlib.decompress(saved[0]).decode('utf-8'), asset.get('url'), None
    if st.st_size > 250_000_000:
        return None, asset.get('url'), 'file exceeds extraction size limit'
    try:
        if asset['kind'] == 'xml':
            document = ET.fromstring(path.read_bytes(), ET.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
            text = ' '.join(document.itertext())
        else:
            proc = subprocess.run(['pdftotext', '-q', '-enc', 'UTF-8', str(path), '-'],
                                  capture_output=True, timeout=45, check=True)
            text = proc.stdout.decode('utf-8', 'replace')
    except (OSError, subprocess.SubprocessError, ET.XMLSyntaxError) as exc:
        return None, asset.get('url'), type(exc).__name__
    cache.execute('insert or replace into extractions values(?,?)', (signature, zlib.compress(text.encode('utf-8'))))
    return text, asset.get('url'), None


def state_report(school, db, inventory_count):
    states = dict(db.execute('select scan_state,count(*) from papers where active=1 group by scan_state'))
    candidates = dict(db.execute('''select c.state,count(*) from candidates c join papers p
      on p.paper=c.paper and p.fingerprint=c.fingerprint where p.active=1 group by c.state'''))
    result = dict(school=school, at=C.now(), inventory=inventory_count, scan=states,
                  candidates=candidates, local_scan_complete=not states.get('queued', 0),
                  note='Local scanning does not complete the paper/GitHub/wider-web research requirement.')
    C.atomic_json(workdir(school)/'progress.json', result)
    return result


def scan(school, limit=0, seconds=0):
    papers, source = C.inventory(school)
    if papers is None:
        result = dict(school=school, inventory=None, state='awaiting_native_inventory', source=source, at=C.now())
        C.atomic_json(workdir(school)/'progress.json', result)
        return result
    done = C.reviews(school)
    start = time.monotonic()
    with contextlib.closing(connection(school)) as out:
        sync(out, papers)
        path = P.store(school)/'catalog.sqlite'
        catalog = sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=30) if path.is_file() else None
        try:
            indexes = catalog_index(catalog) if catalog else ({}, {}, {})
            count = 0
            queue = out.execute("select paper from papers where active=1 and scan_state='queued' order by paper").fetchall()
            for (key,) in queue:
                if (limit and count >= limit) or (seconds and time.monotonic()-start >= seconds):
                    break
                paper = papers[key]
                review = done.get((key, paper['fingerprint']))
                state, note = 'needs_web', 'No eligible local paper copy'
                with out:
                    if review and review['status'] in C.RESOLVED:
                        state, note = 'resolved', 'Existing current evidenced outcome'
                    else:
                        for url in paper['candidate_urls']:
                            # Native links remain discovery hints until destination association is verified.
                            text = url
                            put_candidates(out, paper, text, paper.get('landing'))
                        wid = local_id(school, paper, *indexes) if catalog else None
                        if wid:
                            text, url, error = read_local(catalog, out, school, wid)
                            if text is not None:
                                # Keep wrong/insufficiently identified copies out of automatic review.
                                identified = ((len(normal(paper.get('title'))) >= 20 and
                                               normal(paper.get('title')) in normal(text.split('\x0c',1)[0][:10000])) or
                                              bool(paper.get('doi') and paper['doi'].casefold() in text.split('\x0c',1)[0][:10000].casefold()))
                                if identified:
                                    n = put_candidates(out, paper, text, url or paper.get('landing'))
                                    state, note = ('candidate' if n else 'local_scanned'), f'Inspected local text; {n} repository leads'
                                else:
                                    state, note = 'scan_error', 'Local text does not confirm current paper title/DOI'
                            else:
                                state, note = 'scan_error', error
                        elif out.execute('select 1 from candidates where paper=? and fingerprint=?',
                                         (key, paper['fingerprint'])).fetchone():
                            state, note = 'candidate', 'Native metadata repository lead'
                    out.execute('update papers set scan_state=?,scan_note=?,updated_at=? where paper=?',
                                (state, note, C.now(), key))
                count += 1
                if count % 100 == 0:
                    print(json.dumps(state_report(school, out, len(papers))), flush=True)
            result = state_report(school, out, len(papers))
        finally:
            if catalog:
                catalog.close()
    return result


class Fetcher:
    """Dedicated campaign cache, with existing school holds and shared origin pacing."""
    def __init__(self, school):
        self.school = school
        root().mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(root()/'web.sqlite', timeout=60)
        self.db.executescript('''
          create table if not exists live(url text primary key,fetched_at text,status int,sha256 text,content_type text,raw_zlib blob,text text);
          create table if not exists robots(host text primary key,fetched_at text,status int,body text);
          create table if not exists blocked(host text primary key,at text,why text);
        ''')

    def fetch(self, url):
        host = (urlsplit(url).hostname or '').lower()
        if host in school_hosts.NEVER_CONTACT or S.host_use(self.school, host) != 'live':
            return None, 'school/host access hold'
        original = W.db_path(self.school)
        if original.is_file():
            with sqlite3.connect(original.as_uri()+'?mode=ro', uri=True, timeout=15) as old:
                tables = {r[0] for r in old.execute("select name from sqlite_master where type='table'")}
                if 'blocked' in tables and old.execute('select 1 from blocked where host=?', (host,)).fetchone():
                    return None, 'existing school capture host block'
                if 'robots' in tables:
                    row = old.execute('select status,body from robots where host=?', (host,)).fetchone()
                    if row and not all(W.robots_decision(row[0], row[1], url)[:2]):
                        return None, 'existing school robots refusal'
        result = W.live(self.db, url, same_origin=True, min_delay=15 if host.endswith('arxiv.org') else 2)
        if not result or result[0] != 200:
            return None, 'access refused or HTTP '+str(result[0] if result else 'blocked')
        row = self.db.execute('select sha256,raw_zlib from live where url=?', (url,)).fetchone()
        raw = zlib.decompress(row[1])
        if hashlib.sha256(raw).hexdigest() != row[0]:
            raise ValueError('repository capture hash mismatch')
        return raw, None


def repo_match(raw, paper):
    """Conservative automatic association: README introduction, exact identity, source tree."""
    soup = BeautifulSoup(raw, 'html.parser')
    article = soup.select_one('article')
    if not article:
        return None
    text = article.get_text(' ', strip=True)
    title = normal(paper.get('title'))
    intro = text[:3500]
    exact_title = len(title) >= 20 and title in normal(intro)
    exact_doi = bool(paper.get('doi') and paper['doi'].casefold() in intro.casefold())
    implementation = re.search(r'implementation|source code|research code|code (?:for|of|to|release)|repository contains|experiments from', intro, re.I)
    headings = [normal(h.get_text(' ', strip=True)) for h in article.select('h1,h2')[:3]]
    title_heading = len(title) >= 20 and title in headings
    # Require a source entry in the repository navigation, outside README prose.
    has_source = any(
        article not in a.parents and (
            (('/blob/' in a['href'] or '/-/blob/' in a['href']) and SOURCE.search(a['href']+' ')) or
            re.search(r'/(?:tree|blob)/[^/]+/(?:src|python|code|scripts|notebooks)(?:["/]|$)', a['href']))
        for a in soup.select('a[href]'))
    if not has_source or not ((exact_title or exact_doi) and (implementation or title_heading)):
        return None
    commit = re.search(rb'"currentOid":"([a-f0-9]{40})"', raw)
    return dict(commit=commit[1].decode() if commit else None,
                relationship='official' if re.search(r'official (?:implementation|code)', intro, re.I) else 'author',
                basis='Paper text links this repository near a code statement; README introduction confirms exact paper title/DOI and source files are present.')


def commit_reviews(school, db, pending):
    # Canonical evidence must be durable before a queue item is completed.
    C.record_many(school, [item[0] for item in pending])
    with db:
        for review, (key, fingerprint, url) in pending:
            db.execute('update candidates set state=? where paper=? and fingerprint=? and url=?',
                       ('found', key, fingerprint, url))
            db.execute("update papers set scan_state='resolved',verify_state='found',updated_at=? where paper=? and fingerprint=?",
                       (C.now(),key,fingerprint))


def verify(school, limit=0, seconds=0):
    papers, _ = C.inventory(school)
    if papers is None:
        return dict(school=school, state='awaiting_native_inventory')
    start, count, found = time.monotonic(), 0, 0
    fetcher = Fetcher(school)
    evidence_dir = workdir(school)/'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    try:
        with contextlib.closing(connection(school)) as db:
            existing = C.reviews(school)
            queued = db.execute('''select c.paper,c.fingerprint,c.url,c.source_url,c.source_sha256,c.quote,c.code_statement
              from candidates c join papers p on c.paper=p.paper and c.fingerprint=p.fingerprint
              where p.active=1 and c.state in ('queued','ready') order by c.code_statement desc,c.paper,c.url''').fetchall()
            pending = []
            for key, fingerprint, url, source_url, source_sha, excerpt, code_statement in queued:
                if (limit and count >= limit) or (seconds and time.monotonic()-start >= seconds):
                    break
                if key not in papers or papers[key]['fingerprint'] != fingerprint:
                    continue
                status, note = 'needs_review', 'No explicit code-availability statement near this link'
                current = existing.get((key, fingerprint))
                if current and current['status'] in C.RESOLVED:
                    status, note = 'resolved', 'Existing current evidenced outcome'
                elif code_statement and source_url and source_url.startswith(('https://','http://')):
                    raw, error = fetcher.fetch(url)
                    match = repo_match(raw, papers[key]) if raw else None
                    if not raw:
                        status, note = 'blocked', error
                    elif not match:
                        note = 'Repository association/source availability requires manual review'
                    else:
                        body = raw.decode('utf-8', 'replace')
                        # Literal self-link and association excerpt come from the captured repository source.
                        marker = next((str(m[0]) for m in re.finditer(r'<(?:meta|link)[^>]+(?:content|href)=["\'][^"\']*'+re.escape(url)+r'[^"\']*["\'][^>]*>', body)), None)
                        if marker is None:
                            note = 'Repository canonical URL not available as literal captured evidence'
                        else:
                            repo_sha = hashlib.sha256(raw).hexdigest()
                            repo_path = evidence_dir/(repo_sha+'.html')
                            repo_path.write_bytes(raw)
                            source_raw = zlib.decompress(db.execute('select raw_zlib from sources where sha256=?', (source_sha,)).fetchone()[0])
                            source_path = evidence_dir/(source_sha+'.txt')
                            source_path.write_bytes(source_raw)
                            art = re.search(r'<article\b[^>]*>', body)
                            quote_text = body[art.start():min(art.start()+5000, body.index('</article>', art.start())+10)]
                            repo = dict(url=url, relationship=match['relationship'], evidence_sha256=repo_sha,
                                        match_basis=match['basis'])
                            if match['commit']:
                                repo['commit'] = match['commit']
                            review = dict(paper=key, fingerprint=fingerprint, status='found',
                                          reviewed_by='paper-code-campaign-20261210',
                                          note='Conservative automatic positive review from current-identity local paper text and inspected repository. No negative outcome inferred.',
                                          searches=[dict(route='paper', url=source_url, query=papers[key]['title'], outcome='Inspected stored paper text and followed code link'),
                                                    dict(route='github' if urlsplit(url).hostname=='github.com' else 'web',url=url,query=papers[key]['title'],outcome='Inspected repository README and source tree')],
                                          evidence=[dict(url=url,file=str(repo_path),sha256=repo_sha,quote=marker),
                                                    dict(url=url,file=str(repo_path),sha256=repo_sha,quote=quote_text),
                                                    dict(url=source_url,file=str(source_path),sha256=source_sha,quote=excerpt)], repositories=[repo])
                            C.validate_review(review, papers[key])
                            pending.append((review,(key,fingerprint,url)))
                            existing[(key, fingerprint)] = review
                            status, note = 'ready', match['basis']
                            found += 1
                with db:
                    db.execute('update candidates set state=?,note=? where paper=? and fingerprint=? and url=?',
                               (status,note,key,fingerprint,url))
                count += 1
                if len(pending) >= 20:
                    commit_reviews(school, db, pending)
                    pending.clear()
                    C.write(C.compute(school))
                if count % 25 == 0:
                    print(json.dumps(dict(school=school,verified_candidates=count,found=found)), flush=True)
            if pending:
                commit_reviews(school, db, pending)
            C.write(C.compute(school))
            return state_report(school, db, len(papers)) | dict(verified_candidates=count, found_this_run=found)
    finally:
        fetcher.db.close()


def inventory():
    schools = []
    for school in S.keys():
        result = C.compute(school)
        schools.append(dict(school=school, papers=(result['summary'] or {}).get('papers'),
                            labs=len(result['labs']), searched=(result['summary'] or {}).get('searched'),
                            found=(result['summary'] or {}).get('found'), source=result['source'],
                            state='queued' if result['summary'] is not None else 'awaiting_native_inventory'))
    output = dict(at=C.now(), schools=schools, scope='Every current admitted paper in every PI lab in every configured university',
                  school_count=len(schools), paper_entries=sum(r['papers'] or 0 for r in schools),
                  labs=sum(r['labs'] for r in schools), note='Shared papers count once per school and inherit results in each containing lab.')
    C.atomic_json(root()/'inventory.json', output)
    return output


def without_code(value):
    if isinstance(value,dict):
        return {key:without_code(child) for key,child in value.items() if key!='paper_code'}
    if isinstance(value,list):
        return [without_code(child) for child in value]
    return value


def refresh_table():
    """Refresh only code observations; preserve every other measured quantity."""
    for school in S.keys():
        C.write(C.compute(school))
    root().mkdir(parents=True,exist_ok=True)
    session='paper-code-report-'+str(os.environ.get('SLURM_JOB_ID') or os.getpid())
    env=dict(os.environ,ATLAS_SESSION=session)
    command=[str(P.CODE/'bin/atlas'),'task','land-lock']
    lock=subprocess.run(command+['acquire'],env=env,capture_output=True,text=True)
    if lock.returncode:
        result=dict(at=C.now(),state='deferred',reason='Another session is integrating changes; canonical school reports are refreshed.')
        C.atomic_json(root()/'table-refresh.json',result)
        return result
    try:
        report_rel=Path('reports/schools/easy-wins-20261126')
        current=P.CODE/report_rel
        expected={name:(current/name).read_bytes() for name in
                  ['snapshot.json','onboarding-snapshot.json','snapshot-ranked.json','table.md','table.csv','table.txt']}
        old=json.loads(expected['snapshot-ranked.json'])
        with tempfile.TemporaryDirectory(prefix='table-',dir=root()) as directory:
            stage=Path(directory)
            for name in ['snapshot.json','onboarding-snapshot.json']:
                (stage/name).write_bytes(expected[name])
            env.update(ATLAS_PROGRESS_OUT_DIR=str(stage),PYTHONPATH=str(Path(__file__).resolve().parent))
            script=Path(__file__).resolve().parents[1]/report_rel/'render.py'
            subprocess.run([sys.executable,str(script)],env=env,check=True,capture_output=True,text=True)
            new=json.loads((stage/'snapshot-ranked.json').read_text())
            if without_code(old)!=without_code(new):
                raise ValueError('Renderer changed non-code measurements; no shared table files replaced')
            if any((current/name).read_bytes()!=raw for name,raw in expected.items()):
                raise ValueError('Progress inputs changed while rendering; no shared table files replaced')
            for name in ['snapshot-ranked.json','table.md','table.csv','table.txt']:
                with tempfile.NamedTemporaryFile(dir=current,delete=False) as stream:
                    stream.write((stage/name).read_bytes());temporary=stream.name
                os.replace(temporary,current/name)
        result=dict(at=C.now(),state='updated',table=str(current/'table.md'),non_code_measurements_unchanged=True)
        C.atomic_json(root()/'table-refresh.json',result)
        return result
    finally:
        subprocess.run(command+['release'],env=env,check=True,capture_output=True,text=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['inventory','scan','verify','status','queue','report'])
    parser.add_argument('--school')
    parser.add_argument('--school-index', type=int)
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--seconds', type=int, default=0)
    args = parser.parse_args(argv)
    if args.limit < 0 or args.seconds < 0:
        parser.error('limits must be nonnegative; zero means unbounded')
    if args.action == 'inventory':
        result = inventory()
    elif args.action == 'report':
        result = refresh_table()
    else:
        school = args.school
        if args.school_index is not None:
            school = json.loads((root()/'inventory.json').read_text())['schools'][args.school_index]['school']
        if not school or school not in S.keys():
            parser.error('choose a configured --school or --school-index')
        workdir(school).mkdir(parents=True, exist_ok=True)
        with (workdir(school)/(args.action+'.lock')).open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.action == 'scan':
                result = scan(school,args.limit,args.seconds)
            elif args.action == 'verify':
                result = verify(school,args.limit,args.seconds)
            else:
                with contextlib.closing(connection(school)) as db:
                    if args.action == 'status':
                        result = state_report(school,db,db.execute('select count(*) from papers where active=1').fetchone()[0])
                    else:
                        result = []
                        for (payload,) in db.execute("select payload from papers where active=1 and scan_state!='resolved' limit ?",(args.limit or -1,)):
                            paper = json.loads(payload)
                            query = quote('"'+str(paper.get('title') or paper['paper'])+'" code')
                            result.append(paper | dict(search_urls=dict(paper=paper.get('landing'),github='https://github.com/search?type=repositories&q='+query,web='https://www.google.com/search?q='+query)))
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
