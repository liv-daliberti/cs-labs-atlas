"""Verify selected source identities survived the complete native builder."""
import json
import sys

import atlas_paths as P

school = sys.argv[1]
root = P.SCRATCH / 'ucla-technion-papers-20261208'
receipt = json.loads((root / f'{school}-native-identity-integration.json').read_text())
native = {p['pi']: p for p in json.loads(P.data('pis.json', school).read_text())}
for name, row in receipt['applied'].items():
    assert set(row['openalex']) <= set(native[name]['reviewedOpenAlex']), name
for binding in receipt['aliases']:
    assert binding['pid'] in native[binding['pi']]['dblp'], binding
    assert set(binding['aliases']) <= set(native[binding['pi']]['names']), binding
spelling_path = root / f'{school}-hsieh-spelling-review.json'
if spelling_path.exists():
    spelling = json.loads(spelling_path.read_text())
    assert set(spelling['aliases']) <= set(native[spelling['pi']]['names'])
    extension = json.loads((root / f'{school}-spelling-bibliography-extension.json').read_text())
    assert extension['professional_name_reference']['pid'] in native[spelling['pi']]['dblp'], spelling['pi']
print(json.dumps(dict(school=school, verified_author_ids=sum(len(row['openalex']) for row in receipt['applied'].values()),
                      source_alias_bindings=len(receipt['aliases']), native_labs=len(native), status='pass')))
