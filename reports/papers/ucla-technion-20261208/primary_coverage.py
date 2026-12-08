"""Record per-lab primary search attempts, without certifying source acceptance."""
import json
import sys

import atlas_paths as P
import discovery_marker

school = sys.argv[1]
result = dict(school=school, discovery=discovery_marker.status(school),
              interpretation='Every lab needs a recorded source search; access failures remain access gaps. Search completion is not publication-list or scientific source acceptance.')
assert result['discovery']['complete'], result
source = P.data('labpage-additions.json', school)
if source.exists():
    additions = json.loads(source.read_text())
    result['unaccepted_primary_proposals'] = {key: len(additions.get(key) or []) for key in ('students', 'papers')}
result['discovery_files'] = [str(path) for path in discovery_marker.record_files(school)]
out = P.SCRATCH / 'ucla-technion-papers-20261208' / f'{school}-primary-source-coverage.json'
out.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
