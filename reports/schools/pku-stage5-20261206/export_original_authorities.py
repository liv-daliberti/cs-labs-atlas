"""Retain exact original XML for every person and work in a frozen export."""
import gzip
import hashlib
import json
import os
import zlib

import atlas_paths as P
import dblp_dump_persons as D
import school_web as W

ROOT = P.SCRATCH / 'stage5-pku-20261206'
source = ROOT / os.environ.get('ATLAS_PKU_AUTHORITY_EXPORT', 'next-owned-candidate-dblp-persons.json.gz')
out = ROOT / (source.stem.replace('.json', '') + '-original-xml.json.gz')
assert not out.exists(), 'Immutable original export already exists'
original = json.loads(gzip.decompress(source.read_bytes()))
people = {'homepages/' + p.split('/pid/', 1)[1]: p for p in original['persons']}
works = {w['key']: w for p in original['persons'].values() for w in p['pubs']}
bundle = dict(source=str(source), source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
              dump=str(P.DBLP_DUMP_XML), dump_stat=list(P.DBLP_DUMP_XML.stat())[:10], persons={}, publications={})
for typ, key, body in D.records():
    if key in people and typ == 'www':
        bundle['persons'][people[key]] = dict(key=key, raw_person_xml=body, sha256=hashlib.sha256(body.encode()).hexdigest())
    elif key in works and typ != 'www':
        rec = works[key]
        names = [D.text(a) for _, a in D.AUTH.findall(body)]
        assert names == [a[0] for a in rec['authors']], key
        assert D.text(D.TITLE.search(body).group(1)) == rec['title'], key
        bundle['publications'][key] = dict(key=key, raw_record_xml=body, sha256=hashlib.sha256(body.encode()).hexdigest())
assert len(bundle['persons']) == len(people), (len(bundle['persons']), len(people))
assert len(bundle['publications']) == len(works), (len(bundle['publications']), len(works))
out.write_bytes(gzip.compress(json.dumps(bundle, ensure_ascii=False).encode(), mtime=0))
print('ORIGINAL_AUTHORITY_EXPORTED', str(out), len(people), len(works), hashlib.sha256(out.read_bytes()).hexdigest(), flush=True)
# Inspect publisher-deposited author metadata for concrete mixed-record leads.
W.db_path = lambda key: ROOT / 'research-captures.sqlite'
c = W.con('pku')
receipts = []
for doi in ['10.1016/j.compedu.2022.104647', '10.1145/3572549.3572605', '10.1007/s11432-023-3990-4']:
    url = 'https://api.crossref.org/works/' + doi
    result = W.live(c, url, same_origin=True, min_delay=2)
    row = c.execute('select status,sha256,raw_zlib,content_type from live where url=?', (url,)).fetchone()
    receipt = dict(doi=doi, url=url, stock_result=result, source_kind='Publisher-deposited Crossref metadata, not full article text')
    if row:
        status, sha, raw, content_type = row
        body = zlib.decompress(raw)
        assert hashlib.sha256(body).hexdigest() == sha
        path = ROOT / 'original-sources' / (sha + '.raw')
        path.write_bytes(body)
        receipt.update(status=status, sha256=sha, path=str(path), content_type=content_type)
    receipts.append(receipt)
    (ROOT / 'original-sources' / 'sun-scope-crossref-receipts.json').write_text(json.dumps(receipts, ensure_ascii=False, indent=2) + '\n')
    print('SUN_PRIMARY_METADATA', doi, result[:2] if result else None, flush=True)
c.close()
