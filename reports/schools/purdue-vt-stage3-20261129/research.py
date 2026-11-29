"""Export exact cached website evidence for manual Stage 3 preparation.

Run with the school's private CS_ATLAS_CODE overlay. This creates an evidence
inventory, never a verdict, and never makes a network request.
"""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

from bs4 import BeautifulSoup

import atlas_paths as P
import lab_websites as W


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('school')
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    doc = json.loads(P.data('lab-websites.json', args.school).read_text())
    rows = [r for r in doc['labs'] if r.get('coverage') == 'pending']
    targets = set()
    for r in rows:
        targets.update(c['url'] for c in r.get('official_profile_candidates', []))
        targets.update(c['url'] for c in r.get('checks', [])
                       if c.get('url') and c.get('source') in
                       ('school_profile', 'candidate_site', 'school_profile_link'))
        targets.update(u for u in (r.get('rejected_url'), r.get('url')) if u)
    wanted = {W.normalized_link(u) for u in targets}
    captures = {}
    for path in W.capture_stores(args.school):
        con = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        con.row_factory = sqlite3.Row
        try:
            for row in con.execute('select url,final_url,capture_url,fetched_at,status,sha256,content,error from captures where status=200 and content is not null'):
                r = dict(row)
                key = W.normalized_link(r['url'])
                if key not in wanted or r.get('error'):
                    continue
                raw = W.capture_body_view(r['content'])
                if not raw or hashlib.sha256(raw).hexdigest() != r['sha256']:
                    # Preserve the original hash when HTTP gzip decoding is
                    # necessary; only the original stored bytes can certify it.
                    import zlib
                    original = r['content']
                    try:
                        original = zlib.decompress(original)
                    except zlib.error:
                        pass
                    if hashlib.sha256(original).hexdigest() != r['sha256']:
                        continue
                soup = BeautifulSoup(raw, 'html.parser')
                for tag in soup(['script', 'style', 'noscript']):
                    tag.decompose()
                text = soup.get_text(' ', strip=True)
                name = r['sha256'] + '.txt'
                (args.out / name).write_text(text)
                links = [dict(url=u, anchor=a, href=h) for u, a, h in W.literal_links(raw, r['url'])]
                item = {k: r[k] for k in ('url', 'final_url', 'capture_url', 'fetched_at', 'sha256')}
                item.update(text_file=name, title=soup.title.get_text(' ', strip=True) if soup.title else '',
                            text_preview=text[:500], links=links, store=str(path))
                captures.setdefault(key, []).append(item)
        finally:
            con.close()
    result = []
    for r in rows:
        urls = list(dict.fromkeys([c['url'] for c in r.get('official_profile_candidates', [])]
                    + [u for u in (r.get('rejected_url'), r.get('url')) if u]))
        result.append(dict(pi=r['pi'], gaps=r.get('evidence_gaps'), candidates=[
            dict(url=u, captures=captures.get(W.normalized_link(u), [])) for u in urls]))
    out = args.out / 'inventory.json'
    out.write_text(json.dumps(dict(school=args.school, rows=result), ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(school=args.school, pending=len(rows), urls=len(targets),
                          cached_urls=len(captures), inventory=str(out))))


if __name__ == '__main__':
    main()
