"""Read one project through NIH's documented public API, retaining exact request and response bytes."""
import hashlib
import json
import time
import zlib

import requests
import atlas_paths as P
import school_config as S
import school_web as W


def main():
    assert P.overlay_main() is not None
    con = W.con('brown')
    url = 'https://api.reporter.nih.gov/v2/projects/search'
    assert S.host_use('brown', 'api.reporter.nih.gov') == 'live'
    ok, delay = W.robots_ok(con, url)
    if not ok:
        raise SystemExit('NIH API robots policy did not allow this request')
    body = json.dumps(dict(criteria=dict(appl_ids=[9919647]), offset=0, limit=1), separators=(',', ':')).encode()
    request_sha = hashlib.sha256(body).hexdigest()
    with W.shared_origin_slot('api.reporter.nih.gov', max(delay, 1)):
        response = requests.post(url, data=body, headers={'User-Agent': W.UA, 'Content-Type': 'application/json'}, timeout=60, allow_redirects=False)
    raw = response.content
    sha = hashlib.sha256(raw).hexdigest()
    observed = time.strftime('%Y-%m-%dT%H:%M:%S')
    con.execute('create table if not exists stage4_http_sources (method text, url text, request_sha256 text, request_body blob, status int, sha256 text, content_type text, observed text, raw_zlib blob, primary key(method,url,request_sha256))')
    con.execute('insert or replace into stage4_http_sources values (?,?,?,?,?,?,?,?,?)', ('POST', url, request_sha, body, response.status_code, sha, response.headers.get('Content-Type'), observed, zlib.compress(raw, 6)))
    con.commit()
    record = dict(url=url, method='POST', request_body=body.decode(), request_sha256=request_sha, status=response.status_code, sha256=sha, observed=observed)
    if response.status_code == 200:
        data = json.loads(raw)
        record['project'] = data.get('results')
    (P.SCRATCH / 'brown-s34-20261214' / 'nih-source.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record), flush=True)


if __name__ == '__main__':
    main()
