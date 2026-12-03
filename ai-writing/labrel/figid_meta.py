"""I2b metadata for the I2 sample: per paper its author keys (byline from every school's lab_papers: 'surname|first initial', the lab PI removed), first author,
OpenAlex venue / subfield / topic (entropy32 oameta), and the open licence of a hosted copy (reader export: decision 'host', licence CC*/public domain) with source url.
Must run with CS_ATLAS_EMBEDDINGS=<40-school emb> CS_ATLAS_AI_SCHOOLS=all (asserted: 40 schools). -> OUT/deep/meta.parquet"""
import gzip
import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / 'tools'))
import ai_schools as AS  # noqa: E402
import atlas_paths as P  # noqa: E402
import figid_select as S  # noqa: E402

OPEN = {'cc-by', 'cc-by-sa', 'cc-by-nc', 'cc-by-nc-sa', 'cc-by-nd', 'cc-by-nc-nd', 'cc0', 'public-domain'}
E32 = S.E32


def akey(name):
    t = re.sub(r'[^a-z ]', '', re.sub(r'\s+', ' ', str(name or '').lower().replace('-', ' '))).split()
    return f'{t[-1]}|{t[0][0]}' if len(t) >= 2 else (t[0] if t else '')


def main():
    assert len(AS.ALL40) == 40, len(AS.ALL40)
    s = pd.read_parquet(S.OUT / 'sample.parquet')
    ks = set(s['k'])
    by, lic = {}, {}
    for sc in AS.ALL40:
        f = P.data('lab_papers.jsonl.gz', sc)
        if f.exists():
            with gzip.open(f, 'rt') as fh:
                for line in fh:
                    r = json.loads(line)
                    for k in {(r.get('oa') or '').rsplit('/', 1)[-1], r.get('work'), r.get('doi')}:
                        if k in ks and k not in by:
                            by[k] = r.get('byline') or []
        g = P.data('reader.jsonl.gz', sc)
        if g.exists():
            with gzip.open(g, 'rt') as fh:
                for line in fh:
                    r = json.loads(line)
                    k = (r.get('oa') or '').rsplit('/', 1)[-1]
                    if k in ks and r.get('decision') == 'host' and r.get('license') in OPEN:
                        lic[k] = dict(license=r['license'], source_url=r.get('source_url'), school_copy=sc, sha256=r.get('sha256'), basis=r.get('license_basis'), title_r=r.get('title'))
    pis = {l: akey(l.split('::', 1)[1]) for l in s['lab'].unique()}
    rows = []
    for r in s.itertuples():
        b = by.get(r.k, [])
        keys = sorted({akey(x) for x in b} - {pis[r.lab], ''})
        rows.append((r.k, len(b), akey(b[0]) if b else '', json.dumps(keys), pis[r.lab] in {akey(x) for x in b}))
    m = pd.DataFrame(rows, columns=['k', 'n_authors', 'first_author', 'authors', 'pi_in_byline'])
    om = pd.read_parquet(E32 / 'oameta' / 'oameta.parquet', columns=['k', 'topic_id', 'topic', 'subfield', 'field', 'source_id', 'venue', 'venue_type'])
    m = m.merge(om.drop_duplicates('k'), on='k', how='left')
    ld = pd.DataFrame([dict(k=k, **v) for k, v in lic.items()])
    m = m.merge(ld, on='k', how='left') if len(ld) else m
    out = S.OUT / 'deep'
    out.mkdir(exist_ok=True)
    m.to_parquet(out / 'meta.parquet')
    print(dict(papers=len(m), with_byline=int((m['n_authors'] > 0).sum()), pi_in_byline=float(m['pi_in_byline'].mean()), venue=int(m['venue'].notna().sum()),
               topic=int(m['topic_id'].notna().sum()), licensed=int(m['license'].notna().sum()) if 'license' in m else 0))


if __name__ == '__main__':
    main()
