"""Bounded source-only capture: five frozen VT PDF leads, no catalog writes."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import sqlite3
import subprocess
from urllib.parse import urlsplit
import zlib


def main():
    tools = Path(os.environ['CS_ATLAS_TOOLS'])
    spec = importlib.util.spec_from_file_location('school_web', tools / 'school_web.py')
    web = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(web)  # existing trusted isolated-interpreter bootstrap
    P = web.P
    base = P.SCRATCH / 'purdue-vt-stage3-20261129/copy-review'
    out = base / 'vt-five-pdf-fetch'
    out.mkdir(parents=True, exist_ok=True)
    os.environ['COPY_QUALITY_CACHE_DIR'] = str(out / 'quality-cache')
    reuse = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'local-reuse/reuse_import.py'))
    F = reuse['F']
    rule = runpy.run_path(str(Path(os.environ['CS_ATLAS_FULLTEXT_PUSH']) / 'identity_rule.py'))
    inputs = base / 'vt-raw-reuse/literal-missing-pdf-url-leads.json'
    wanted = {
        'https://people.cs.vt.edu/~shaffer/Papers/Ellis20.pdf',
        'https://yaogroup.cs.vt.edu/papers/Sazzadur_TDSC.pdf',
        'https://yaogroup.cs.vt.edu/papers/Android-Rewriting-FEAST-2017.pdf',
        'https://yaogroup.cs.vt.edu/papers/CCS-SafeConfig-2017.pdf',
        'https://www.usenix.org/system/files/usenixsecurity26-lee-jiho.pdf',
    }
    leads = [x for x in json.loads(inputs.read_text())['rows'] if x['proposed_pdf_url'] in wanted]
    assert len(leads) == 5 and {x['proposed_pdf_url'] for x in leads} == wanted
    native_path = P.data('lab_papers.jsonl.gz', 'vt')
    native_bytes = native_path.read_bytes()
    assert hashlib.sha256(native_bytes).hexdigest() == 'b3fed34ecbeb711c821cf5bfe9e9bcd7a04e02064f8bf0371b1f97096039d962'
    native = {}
    for line in gzip.decompress(native_bytes).splitlines(keepends=True):
        row = json.loads(line)
        native.setdefault(row['work'] or row['oa'], (row, hashlib.sha256(line).hexdigest()))
    catalog_path = (P.store('vt') / 'catalog.sqlite').resolve()
    catalog = sqlite3.connect(catalog_path.as_uri() + '?mode=ro', uri=True)
    catalog.row_factory = sqlite3.Row
    # Read earlier source refusals before any network. No earlier capture is changed.
    inventory = json.loads((base / 'vt-raw-reuse/inventory.json').read_text())
    sources = [Path(x['path']) for x in inventory['stores'] if x['exists']]
    policy_receipts = []
    denied_urls = set()
    denied_hosts = set()
    hosts = {urlsplit(x).netloc for x in wanted}
    shared_denials = P.RATE_STAMPS / 'labpage-live-denials.json'
    if shared_denials.is_file():
        for host, reason in json.loads(shared_denials.read_text()).items():
            if host in hosts:
                denied_hosts.add(host)
                policy_receipts.append(dict(source=str(shared_denials), host=host, reason=reason))
    for path in dict.fromkeys(sources):
        con = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        if 'blocked' in tables:
            for host, why in con.execute('select host,why from blocked'):
                if host in hosts:
                    denied_hosts.add(host)
                    policy_receipts.append(dict(source=str(path), host=host, reason=why))
        for table in ('live', 'captures'):
            if table not in tables:
                continue
            columns = {r[1] for r in con.execute('pragma table_info(' + table + ')')}
            if not {'url', 'status'} <= columns:
                continue
            for row in con.execute('select * from ' + table + ' where status in (401,403,429,999)'):
                r = dict(zip([c[1] for c in con.execute('pragma table_info(' + table + ')')], row))
                host = urlsplit(r['url']).netloc
                if host not in hosts:
                    continue
                body = r.get('raw_zlib') or r.get('content') or b''
                try:
                    body = zlib.decompress(body)
                except zlib.error:
                    pass
                denied_urls.add(r['url'])
                if not web.path_denial(r['status'], body):
                    denied_hosts.add(host)
                policy_receipts.append(dict(source=str(path), url=r['url'], host=host, status=r['status'], source_sha256=r.get('sha256')))
        con.close()
    capture = out / 'captures.sqlite'
    web.db_path = lambda key: capture
    con = web.con('vt')
    web._blocked.update(denied_hosts)
    results = []
    for lead in leads:
        url = lead['proposed_pdf_url']
        n, line_sha = native[lead['native_key']]
        work = catalog.execute('select * from works where id=?', (lead['catalog_work_id'],)).fetchone()
        assert work is not None
        record = dict(lead=lead, native=dict(title=n['title'], doi=n.get('doi'), year=n.get('year'), ordered_authors=n.get('byline') or [], record_line_sha256=line_sha), catalog_before=dict(work), requested_url=url)
        if url in denied_urls or urlsplit(url).netloc in denied_hosts:
            record.update(outcome='held_previous_access_refusal', network_request_attempted=False)
        else:
            got = web.live(con, url, min_delay=3)
            record.update(network_request_attempted=True, guarded_result=got and dict(status=got[0], sha256=got[1]))
            stored = con.execute('select status,sha256,raw_zlib,content_type,fetched_at from live where url=?', (url,)).fetchone()
            if got is None or stored is None or stored[0] != 200:
                record['outcome'] = 'held_source_outcome'
            else:
                data = zlib.decompress(stored[2])
                sha = hashlib.sha256(data).hexdigest()
                assert sha == stored[1]
                record.update(sha256=sha, bytes=len(data), content_type=stored[3], fetched_at=stored[4])
                if not data.lstrip().startswith(b'%PDF-'):
                    record['outcome'] = 'held_not_pdf'
                else:
                    path = out / (sha + '.pdf')
                    path.write_bytes(data)
                    record['source_path'] = str(path)
                    record['quality'] = F.CQ.file_quality(path, 'pdf')
                    first = rule['fam']((n.get('byline') or [''])[0])
                    front = rule['page_text'](path, 1, 3)
                    p1 = rule['page_text'](path, 1, 1)
                    (out / (sha + '-front.txt')).write_text(front)
                    full = subprocess.run(['pdftotext', str(path), '-'], capture_output=True, text=True, timeout=90).stdout
                    (out / (sha + '-full.txt')).write_text(full)
                    record['identity_rule'] = rule['judge'](p1, n['title'], first, n.get('doi'), url, None, p12=front, author_authoritative=bool(first))
                    record['mapped_arxiv'] = None
                    try:
                        pages, identity, size = reuse['check']('vt', dict(work), path, sha)
                        record.update(pages=pages, importer_identity=identity, outcome='importer_positive_needs_physical_review')
                        for pg, label in [(1, 'page1'), (pages, 'last')]:
                            image = out / (sha + '-' + label)
                            subprocess.run(['pdftoppm', '-f', str(pg), '-l', str(pg), '-singlefile', '-r', '110', '-png', str(path), str(image)], check=True, capture_output=True, timeout=90)
                            record[label + '_image'] = str(image) + '.png'
                    except Exception as exc:
                        record.update(outcome='held_importer_check', importer_error=str(exc))
        results.append(record)
        receipt = dict(input_leads_path=str(inputs), input_leads_sha256=hashlib.sha256(inputs.read_bytes()).hexdigest(), native_path=str(native_path), native_resolved=str(native_path.resolve()), native_sha256=hashlib.sha256(native_bytes).hexdigest(), native_unchanged=native_path.read_bytes() == native_bytes, catalog_readonly_path=str(catalog_path), capture_path=str(capture), prior_policy_receipts=policy_receipts, imports_performed=0, scored_tests_attempted=0, rows=results)
        (out / 'fetched.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
        print(url, record['outcome'], record.get('bytes'), flush=True)
    assert len(results) == 5
    catalog.close()
    con.close()


if __name__ == '__main__':
    main()
