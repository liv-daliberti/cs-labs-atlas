"""Reuse exact, hash-checked owned-page responses; never replace a response."""
import hashlib
import json
import sqlite3
import zlib

import atlas_paths as P
import periods_school as PS
import school_web as W


def main():
    wanted = {u for p in PS.targets('bu') for u in p['urls']}
    source = P.data('labpage-audit-captures.sqlite', 'bu')
    src = sqlite3.connect(f'file:{source}?mode=ro', uri=True)
    dst = W.con('bu')
    dst.execute('create table if not exists retained_labpage_sources (url text, sha256 text, source_db text, source_row integer, primary key(url,sha256))')
    adopted = []
    query = "select id,url,final_url,fetched_at,sha256,content_type,content from captures where status=200 and error is null and content is not null order by id desc"
    for rowid, url, final, at, sha, ct, content in src.execute(query):
        if url not in wanted or (final and final != url) or 'html' not in (ct or '').lower():
            continue
        if dst.execute('select 1 from live where url=?', (url,)).fetchone():
            continue
        raw = bytes(content)
        if hashlib.sha256(raw).hexdigest() != sha:
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                continue
        if hashlib.sha256(raw).hexdigest() != sha or raw.startswith(b'\x1f\x8b'):
            continue
        changed = dst.execute('insert or ignore into live values (?,?,?,?,?,?,?)',
                              (url, at, 200, sha, ct, zlib.compress(raw), None)).rowcount
        if changed:
            dst.execute('insert or ignore into retained_labpage_sources values (?,?,?,?)', (url, sha, str(source), rowid))
            adopted.append(dict(url=url, sha256=sha, fetched_at=at, source_db=str(source), source_row=rowid))
    dst.commit()
    path = P.SCRATCH / 'bu-s34-papers-20261215' / 'retained-owned-source-reuse.json'
    path.write_text(json.dumps(adopted, indent=2) + '\n')
    print(json.dumps(dict(exact_owned_pages_adopted=len(adopted), receipt=str(path))))


if __name__ == '__main__':
    main()
