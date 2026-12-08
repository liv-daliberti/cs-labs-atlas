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
print(json.dumps(dict(school=school, verified_author_ids=sum(len(row['openalex']) for row in receipt['applied'].values()),
                      source_alias_bindings=len(receipt['aliases']), native_labs=len(native), status='pass')))
