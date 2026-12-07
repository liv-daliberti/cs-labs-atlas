"""Collect complete original DBLP records for finite unreviewed name variants."""
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
P = bootstrap.P
import dblp_dump_persons as D  # noqa: E402

out = P.SCRATCH / 'first40-stage05-20261203/pku-fuqing-source-1207'
out.mkdir(exist_ok=True)
queries = ['Fuqing Yang', 'Fu-Qing Yang', 'Fu Qing Yang', 'Yang Fuqing']
normal_names = {D.base(name) for name in queries}
target = out / 'complete-candidates.json.gz'
original_target = out / 'complete-original-xml.json.gz'
assert not target.exists() and not original_target.exists()
D.OUT = target
D.ONE = 'pku'
D.SCHOOLS = ['pku']
D.source_targets = lambda school: (set(), normal_names)
original_records = D.records
pass_number = 0
owners = set()
people, publications = {}, {}
def signature(path):
    stat = path.stat()
    return dict(bytes=stat.st_size, modified_ns=stat.st_mtime_ns)
before = signature(P.DBLP_DUMP_XML)
def records():
    global pass_number
    pass_number += 1
    for typ, key, body in original_records():
        if pass_number == 1 and typ == 'www' and key.startswith('homepages/'):
            aliases = [D.text(value) for _, value in D.AUTH.findall(body)]
            if any(D.base(name) in normal_names for name in aliases):
                people['https://dblp.org/pid/' + key.split('/', 1)[1]] = dict(
                    key=key, raw_person_xml=body, sha256=hashlib.sha256(body.encode()).hexdigest())
                owners.update(aliases)
        elif pass_number == 2 and typ not in ('www', 'data'):
            if any(D.text(value) in owners for _, value in D.AUTH.findall(body)):
                publications[key] = dict(key=key, type=typ, raw_record_xml=body,
                                         sha256=hashlib.sha256(body.encode()).hexdigest())
        yield typ, key, body
D.records = records
D.main()
assert signature(P.DBLP_DUMP_XML) == before
derived = json.loads(gzip.decompress(target.read_bytes()))
assert set(people) == set(derived['persons'])
assert set(publications) == {work['key'] for person in derived['persons'].values() for work in person['pubs']}
bundle = dict(dump=str(P.DBLP_DUMP_XML), dump_signature=before,
              exact_discovery_queries=queries, aliases_unreviewed=True,
              source=str(target), source_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
              persons=people, publications=publications,
              notice='Complete original discovery only. No PI alias, identity, chronology, publication or absence decision.')
original_target.write_bytes(gzip.compress(json.dumps(bundle, ensure_ascii=False).encode(), mtime=0))
receipt = dict(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
               execution_code_commit=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
               source_recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               dump_stable=True, canonical_writes=[], queries=queries,
               derived=dict(path=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest()),
               original=dict(path=str(original_target), sha256=hashlib.sha256(original_target.read_bytes()).hexdigest()),
               persons=[dict(pid=pid, names=person['names'], records=len(person['pubs']),
                             current_window_records=sum(isinstance(work.get('year'), int) and 2016 <= work['year'] <= 2026 for work in person['pubs']))
                        for pid, person in derived['persons'].items()])
(out / 'discovery-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(receipt, ensure_ascii=False, indent=2), flush=True)
