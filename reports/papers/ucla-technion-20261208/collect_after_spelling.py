"""Extend full bibliography sources after a scoped spelling review; retain the pool."""
import datetime
import gzip
import hashlib
import json
import shutil
import sys

import atlas_paths as P
import dblp_dump_persons as persons

school = sys.argv[1]
assert school == 'ucla'
root = P.SCRATCH / 'ucla-technion-papers-20261208'
source = P.data('dblp-dump-persons-school.json.gz', school)
original = json.loads(gzip.open(source, 'rt').read())
backup = root / f'{school}-persons-before-spelling.json.gz'
assert not backup.exists(), 'Inspect previous extension before another run'
shutil.copy2(source, backup)
persons.OUT = root / f'{school}-persons-after-spelling-extraction.json.gz'
persons.main()
collected = json.loads(gzip.open(persons.OUT, 'rt').read())
merged = dict(original)
merged['persons'] = dict(original['persons'])
merged['persons'].update(collected['persons'])
merged['by_name'] = {key: list(value) for key, value in original.get('by_name', {}).items()}
for key, values in collected.get('by_name', {}).items():
    merged['by_name'][key] = list(dict.fromkeys(merged['by_name'].get(key, []) + values))
for pid, person in original['persons'].items():
    assert pid in merged['persons']
    assert {row['key'] for row in person.get('pubs', [])} <= {row['key'] for row in merged['persons'][pid].get('pubs', [])}
new = [(pid, person) for pid, person in merged['persons'].items() if 'Cho-Jui Hsieh' in person.get('names', [])]
assert len(new) == 1, [(pid, person['names']) for pid, person in new]
pid, person = new[0]
assert not person.get('disambiguation') and person.get('pubs')
temp = source.with_name(source.name + '.spelling.tmp')
with gzip.open(temp, 'wt') as stream:
    json.dump(merged, stream, ensure_ascii=False)
temp.replace(source)
receipt = dict(school=school, created_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               status='Extended source pool only; standard native identity rule still required',
               original_source_sha256=hashlib.sha256(backup.read_bytes()).hexdigest(),
               extended_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
               original_persons=len(original['persons']), extended_persons=len(merged['persons']),
               professional_name_reference=dict(pid=pid, **{key: value for key, value in person.items() if key != 'pubs'}, full_publication_records=len(person['pubs'])),
               all_original_persons_and_publication_keys_preserved=True)
(root / f'{school}-spelling-bibliography-extension.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(receipt, ensure_ascii=False), flush=True)
