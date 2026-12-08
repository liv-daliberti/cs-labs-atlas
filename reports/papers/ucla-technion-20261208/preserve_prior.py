"""Keep existing positive decisions exact while retaining primary-page links."""
import json
import sys

import atlas_paths as P

school = sys.argv[1]
root = P.SCRATCH / 'ucla-technion-papers-20261208'
path = P.data_w('dblp-ids.json', school)
assert path.resolve().is_relative_to((root / f'private-{school}').resolve())
current = json.loads(path.read_text())
homepage = P.data('homepage-identity.json', school)
for name, row in (json.loads(homepage.read_text()) if homepage.exists() else {}).items():
    if row.get('dblp') and not (current.get(name) or {}).get('pid'):
        value = row['dblp']
        current[name] = dict(pid=value['pid'], basis='homepage_link', confidence='medium', homepage=value['url'],
                             sha256=value['sha256'], quote=value['quote'], candidates=1,
                             orcid=[item['orcid'] for item in row.get('orcid', [])])
prior = json.loads((root / 'baseline' / f'{school}-dblp-ids.json').read_text())
for name, value in prior.items():
    if value.get('pid'):
        current[name] = value
path.write_text(json.dumps(current, ensure_ascii=False, indent=1) + '\n')
print(json.dumps({'prior_positive_preserved': sum(bool(v.get('pid')) for v in prior.values()),
                  'positive_ids': sum(bool(v.get('pid')) for v in current.values())}))
