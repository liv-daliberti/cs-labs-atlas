"""Collect source proposals for unresolved PSU appointment years in a private overlay."""
import hashlib
import json
import re
import sqlite3
import urllib.parse
import zlib

from bs4 import BeautifulSoup
import pymupdf
import atlas_paths as P
import periods_school as PS
import school_config as S
import school_web as W
import stage_gate as G


def main():
    key = 'psu'
    out = P.SCRATCH / 'psu-stage4-1213'
    expected = out / 'overlay' / 'school-data' / key
    assert P.data('school-captures.sqlite', key).is_relative_to(expected), 'Private school tree must be explicit in Slurm environment'
    c = W.con(key)
    needed = {x['name']: G.span_gaps(x) for x in G.pis_of(key) if G.span_gaps(x)}
    registry = {r['pi']: r for r in json.loads(P.data('lab-websites.json', key).read_text())['labs']}
    labdb = sqlite3.connect(P.data('labpage-audit-captures.sqlite', key).as_uri() + '?mode=ro', uri=True)
    records = []
    for target in PS.targets(key):
        name = target['name']
        if name not in needed:
            continue
        site = registry.get(name, {})
        # Prefer the reviewed current own site; obsolete directory URLs can each
        # spend minutes timing out without supplying career dates.
        urls = [site['url']] if site.get('url') and site.get('coverage') == 'website' else list(target['urls'])[:1]
        queue = list(dict.fromkeys(urls))
        done = set()
        followed = 0
        while queue:
            url = queue.pop(0)
            if url in done:
                continue
            done.add(url)
            parsed = urllib.parse.urlsplit(url)
            if parsed.scheme not in {'http', 'https'} or 'web.archive.org' in parsed.netloc:
                continue
            # Reuse saved bytes before considering a network fetch.
            row = c.execute('select status,sha256,raw_zlib,content_type,fetched_at from live where url=?', (url,)).fetchone()
            raw = None
            observed = None
            source_url = url
            if row and row[0] == 200:
                status, sha, compressed, ct, observed = row
                raw = zlib.decompress(compressed)
            else:
                cached = labdb.execute('select status,sha256,content,content_type,fetched_at,capture_url from captures where (url=? or final_url=?) and status=200 order by id desc limit 1', (url, url)).fetchone()
                if cached:
                    status, sha, compressed, ct, observed, archive_url = cached
                    raw = zlib.decompress(compressed)
                    source_url = archive_url or url
                elif S.host_use(key, parsed.netloc) == 'live':
                    result = W.live(c, url)
                    status = result[0] if result else None
                    if status == 200:
                        status, sha, compressed, ct, observed = c.execute('select status,sha256,raw_zlib,content_type,fetched_at from live where url=?', (url,)).fetchone()
                        raw = zlib.decompress(compressed)
                    # A redirect is recorded for manual policy review; no blind following.
                else:
                    status = None
            if raw is None:
                records.append(dict(name=name, url=url, status=status, gaps=needed[name]))
                continue
            assert hashlib.sha256(raw).hexdigest() == sha
            if raw.startswith(b'%PDF'):
                with pymupdf.open(stream=raw, filetype='pdf') as doc:
                    text = ' '.join(' '.join(page.get_text() for page in doc).split())
            else:
                text = W.flat(W.extract.blocks(raw, ct, source_url))
            records.append(dict(name=name, url=source_url, page_url=url, status=200, sha256=sha,
                                observed=observed, gaps=needed[name], text=text))
            if 'pdf' not in (ct or '').lower() and followed < 4:
                soup = BeautifulSoup(raw, 'html.parser')
                for a in soup.find_all('a', href=True):
                    label = a.get_text(' ', strip=True)
                    href = a['href']
                    if not (re.search(r'(?i)\bCV\b|curriculum|vitae|biograph|about me|academic|employment', label) or re.search(r'(?i)(?:^|/)[^/]*(?:cv|vitae|vita|bio)[^/]*\.(?:pdf|html?)$', href)):
                        continue
                    link = urllib.parse.urljoin(url, href)
                    dest = urllib.parse.urlsplit(link)
                    # An explicitly linked professional biography/CV only, with its own host policy check.
                    if dest.scheme in {'http', 'https'} and link not in done and link not in queue and S.host_use(key, dest.netloc) == 'live':
                        queue.insert(0, link)
                        followed += 1
                        if followed >= 4:
                            break
            (out / 'source-pages.json').write_text(json.dumps(records, indent=1, ensure_ascii=False))
            print(json.dumps(dict(name=name,url=source_url,status=200,characters=len(text))),flush=True)
        (out / 'source-pages.json').write_text(json.dumps(records, indent=1, ensure_ascii=False))
    print(json.dumps(dict(records=len(records),readable=sum(r.get('status')==200 for r in records))),flush=True)


if __name__ == '__main__':
    main()
