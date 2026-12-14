"""Capture exact faculty-source leads privately, with native host and robots policy."""
import hashlib
import json
import re
import urllib.parse
import zlib

from bs4 import BeautifulSoup
import pymupdf
import atlas_paths as P
import school_config as S
import school_web as W


def main():
    out = P.SCRATCH / 'brown-s34-20261214'
    assert P.overlay_main() is not None
    assert P.data('school-captures.sqlite', 'brown').is_relative_to(out / 'private')
    con = W.con('brown')
    seeds = json.loads((out / 'seeds.json').read_text())
    records = []
    for seed in seeds:
        queue = [seed['url']]
        seen = set()
        followed = 0
        while queue:
            url = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            mode = S.host_use('brown', urllib.parse.urlsplit(url).netloc)
            if mode != 'live':
                records.append(dict(seed, url=url, status='charter_host_' + str(mode)))
                continue
            result = W.live(con, url)
            if not result:
                records.append(dict(seed, url=url, status='robots_or_host_refusal'))
                continue
            status, sha, _ = result
            row = con.execute('select raw_zlib,content_type,fetched_at from live where url=?', (url,)).fetchone()
            raw, ct, observed = zlib.decompress(row[0]), row[1], row[2]
            assert hashlib.sha256(raw).hexdigest() == sha
            record = dict(seed, url=url, status=status, sha256=sha, observed=observed)
            if 300 <= status < 400:
                redirect = json.loads(raw).get('location')
                if redirect and followed < 3:
                    dest = urllib.parse.urljoin(url, redirect)
                    if S.host_use('brown', urllib.parse.urlsplit(dest).netloc) == 'live':
                        queue.append(dest)
                        followed += 1
                record['redirect'] = redirect
            elif status == 200:
                if raw.startswith(b'%PDF'):
                    with pymupdf.open(stream=raw, filetype='pdf') as doc:
                        record['texts'] = [' '.join(' '.join(p.get_text(sort=sort) for p in doc).split()) for sort in (False, True)]
                        record['pages'] = len(doc)
                else:
                    record['texts'] = [W.flat(W.extract.blocks(raw, ct, url))]
                    soup = BeautifulSoup(raw, 'html.parser')
                    record['links'] = [dict(url=urllib.parse.urljoin(url, a['href']), text=' '.join(a.stripped_strings)) for a in soup.find_all('a', href=True)]
                    for link in record['links']:
                        if followed >= 3:
                            break
                        if re.search(r'\bcv\b|curriculum|vitae|\bvita\b', link['text'] + ' ' + link['url'], re.I):
                            if link['url'] not in seen and S.host_use('brown', urllib.parse.urlsplit(link['url']).netloc) == 'live':
                                queue.append(link['url'])
                                followed += 1
            records.append(record)
            (out / 'collected-sources.json').write_text(json.dumps(records, indent=2, ensure_ascii=False) + '\n')
            print(json.dumps({k:v for k,v in record.items() if k not in {'texts','links'}}, ensure_ascii=False), flush=True)
    (out / 'collected-sources.json').write_text(json.dumps(records, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
