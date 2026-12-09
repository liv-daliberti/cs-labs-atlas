"""Retain original DBLP person XML for SNU notes and literal source spellings."""
import gzip
import hashlib
import json
import re

import atlas_paths as P
from dblp_dump_persons import AUTH, NOTE, URL, records, text
import school_config as S

root = P.SCRATCH / 'snu-papers-20261209'
names = {n for p in json.loads((root / 'canonical-before/snu/pis.json').read_text()) for n in p['names']}
names.update(a for r in json.loads((root / 'self-spellings-review.json').read_text()).values() for a in r['aliases'])


def key(name):
    return re.sub(r'[^a-z]', '', re.sub(r'\s+\d{4}$', '', name).lower())


wanted = {key(n) for n in names if re.search(r'[A-Za-z]', n) and '[' not in n}
aff = S.aff_rx('snu')
out = {}
for typ, identifier, body in records():
    if typ != 'www' or not identifier.startswith('homepages/'):
        continue
    ns = [text(a) for _, a in AUTH.findall(body)]
    notes = NOTE.findall(body)
    affiliations = [text(v) for t, v in notes if t == 'affiliation']
    if not any(key(n) in wanted for n in ns) and not any(aff.search(a) for a in affiliations):
        continue
    urls = [text(v) for v in URL.findall(body)]
    pid = 'https://dblp.org/pid/' + identifier.split('/', 1)[1]
    out[pid] = dict(names=ns, urls=urls, affiliations=affiliations,
                    orcid=sorted({m.group(1) for u in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})', u)] if m}),
                    disambiguation=any(t == 'disambiguation' for t, _ in notes),
                    xml=body, sha256=hashlib.sha256(body.encode()).hexdigest())
with gzip.open(root / 'original-person-catalog.json.gz', 'wt') as stream:
    json.dump(dict(dump=P.DBLP_DUMP_FILE, persons=out), stream, ensure_ascii=False)
print(json.dumps(dict(original_person_records=len(out), literal_query_spellings=len(wanted))))
