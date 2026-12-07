"""Discover exact open primary journal copies from DOI-indexed metadata."""
import hashlib
import json
import urllib.parse
import zlib

import atlas_paths as P
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
receipts = []


def fetch(name, url, basis):
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    item = dict(person=name, url=url, basis=basis, stock_result=result)
    body = None
    if row:
        status, sha, compressed, content_type = row
        body = zlib.decompress(compressed)
        assert hashlib.sha256(body).hexdigest() == sha
        path = ROOT / 'original-sources' / (sha + '.raw')
        path.write_bytes(body)
        item.update(status=status, sha256=sha, path=str(path), content_type=content_type)
    receipts.append(item)
    (ROOT / 'original-sources' / 'medical-primary-fetch-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('MEDICAL_PRIMARY', name, url, result[:2] if result else None, flush=True)
    return body if item.get('status') == 200 else None


for name, doi in [('侯艳', '10.1186/s12874-026-02827-y'), ('侯艳', '10.1093/bib/bbag218'),
                  ('隋尧', '10.1016/j.compmedimag.2026.102757')]:
    query = urllib.parse.urlencode(dict(query='DOI:' + doi, format='json', resultType='core'))
    body = fetch(name, 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + query,
                 'Exact DOI from captured institutional work; metadata discovery only, not primary ownership proof')
    if not body:
        continue
    try:
        doc = json.loads(body)
    except ValueError:
        continue
    for work in (doc.get('resultList') or {}).get('result') or []:
        if (work.get('doi') or '').casefold() != doi.casefold():
            continue
        pmcid = work.get('pmcid')
        if isinstance(pmcid, str) and pmcid.startswith('PMC') and pmcid[3:].isdigit():
            fetch(name, 'https://pmc.ncbi.nlm.nih.gov/articles/' + pmcid + '/',
                  'Exact DOI-indexed PMCID; public funder-archive original journal article, ordinary robots/access checks retained')
c.close()
