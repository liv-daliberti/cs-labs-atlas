"""Collect complete exact-name authority candidates with original XML bodies."""
import gzip
import hashlib
import json
import os

import atlas_paths as P
import dblp_dump_persons as D

ROOT = P.SCRATCH / 'stage5-pku-20261206'
names = set(json.loads(os.environ['ATLAS_PKU_AUTHORITY_NAMES']))
target = ROOT / os.environ['ATLAS_PKU_AUTHORITY_FILE']
original_target = target.with_name(target.name.replace('.json.gz', '-original-xml.json.gz'))
assert not target.exists() and not original_target.exists(), 'Fresh immutable source export only'
normal_names = {D.base(n) for n in names}
D.OUT = target
D.source_targets = lambda school: (set(), normal_names)
D.ONE = 'pku'
D.SCHOOLS = ['pku']
base_records = D.records
pass_number = 0
owners = set()
people, publications = {}, {}


def records():
    global pass_number
    pass_number += 1
    for typ, key, body in base_records():
        if pass_number == 1 and typ == 'www' and key.startswith('homepages/'):
            aliases = [D.text(a) for _, a in D.AUTH.findall(body)]
            if any(D.base(n) in normal_names for n in aliases):
                people['https://dblp.org/pid/' + key.split('/', 1)[1]] = dict(key=key, raw_person_xml=body, sha256=hashlib.sha256(body.encode()).hexdigest())
                owners.update(aliases)
        elif pass_number == 2 and typ not in ('www', 'data'):
            if any(D.text(a) in owners for _, a in D.AUTH.findall(body)):
                publications[key] = dict(key=key, raw_record_xml=body, sha256=hashlib.sha256(body.encode()).hexdigest())
        yield typ, key, body


D.records = records
D.main()
derived = json.loads(gzip.decompress(target.read_bytes()))
assert set(people) == set(derived['persons'])
assert set(publications) == {w['key'] for p in derived['persons'].values() for w in p['pubs']}
bundle = dict(source=str(target), source_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
              dump=str(P.DBLP_DUMP_XML), exact_research_query_names=sorted(names),
              no_binding_or_secondary_id_decisions=True, persons=people, publications=publications)
original_target.write_bytes(gzip.compress(json.dumps(bundle, ensure_ascii=False).encode(), mtime=0))
print('COMPLETE_ORIGINAL_AUTHORITY', len(people), len(publications), str(original_target), hashlib.sha256(original_target.read_bytes()).hexdigest(), flush=True)
