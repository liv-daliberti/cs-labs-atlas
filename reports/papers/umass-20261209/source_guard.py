"""Retain prior positive identities and withhold unreviewed homepage ORCID suggestions."""
import copy
import json

import atlas_paths as P

root = P.SCRATCH / 'umass-papers-20261209'
private = (root / 'private-umass').resolve()
path = P.data_w('dblp-ids.json', 'umass')
assert path.resolve().is_relative_to(private)
proposed = json.loads(path.read_text())
prior = json.loads((root / 'canonical-before/umass/dblp-ids.json').read_text())
(root / 'dblp-proposals-original.json').write_text(json.dumps(proposed, ensure_ascii=False, indent=2) + '\n')
held = {}
for name, row in proposed.items():
    if row.get('pid') and row.get('basis') not in ('homepage_url', 'school_affiliation', 'homepage_link', 'orcid'):
        held[name] = copy.deepcopy(row)
        proposed[name] = dict(row, pid=None, held_pid=row['pid'],
                             why='Stock medium-evidence DBLP proposal retained for source review; no strong homepage/institution binding yet.')
for name, row in prior.items():
    if row.get('pid'):
        proposed[name] = row
path.write_text(json.dumps(proposed, ensure_ascii=False, indent=1) + '\n')
(root / 'dblp-medium-proposals-held.json').write_text(json.dumps(held, ensure_ascii=False, indent=2) + '\n')
path = P.data_w('homepage-identity.json', 'umass')
if path.exists():
    original = json.loads(path.read_text())
    (root / 'homepage-identity-original.json').write_text(json.dumps(original, ensure_ascii=False, indent=2) + '\n')
    selected = copy.deepcopy(original)
    for row in selected.values():
        if row.get('orcid'):
            row['orcid_pending_named_owner_review'] = row['orcid']
            row['orcid'] = []
    path.write_text(json.dumps(selected, ensure_ascii=False, indent=1) + '\n')
print(json.dumps(dict(prior_positive_preserved=sum(bool(v.get('pid')) for v in prior.values()),
                      strong_dblp_bindings=sum(bool(v.get('pid')) for v in proposed.values()),
                      medium_proposals_held=len(held))))
