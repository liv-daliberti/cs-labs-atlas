"""Preserve prior SNU positives and hold every unreviewed homepage identifier."""
import copy
import json

import atlas_paths as P
from dblp_ids_school import identity_binds
import school_config as S

root = P.SCRATCH / 'snu-papers-20261209'
private = (root / 'private-snu').resolve()
path = P.data_w('dblp-ids.json', 'snu')
assert path.resolve().is_relative_to(private)
proposed = json.loads(path.read_text())
prior = json.loads((root / 'canonical-before/snu/dblp-ids.json').read_text())
(root / 'dblp-proposals-original.json').write_text(json.dumps(proposed, ensure_ascii=False, indent=2) + '\n')
held = {}
cfg = S.get('snu')['identity']
for name, row in proposed.items():
    basis = row.get('basis')
    if row.get('pid') and (basis not in ('homepage_url', 'school_affiliation', 'orcid')
                           or not identity_binds(cfg, name, row.get('names'), basis)):
        held[name] = copy.deepcopy(row)
        proposed[name] = dict(row, pid=None, held_pid=row['pid'], why='Pending owned identifier evidence under SNU D-0064; name-only proposals cannot bind.')
for name, row in prior.items():
    if row.get('pid'):
        proposed[name] = row
path.write_text(json.dumps(proposed, ensure_ascii=False, indent=1) + '\n')
(root / 'dblp-proposals-held.json').write_text(json.dumps(held, ensure_ascii=False, indent=2) + '\n')
path = P.data_w('homepage-identity.json', 'snu')
if path.exists():
    original = json.loads(path.read_text())
    (root / 'homepage-identity-original.json').write_text(json.dumps(original, ensure_ascii=False, indent=2) + '\n')
    # Literal links need named-owner review; a faculty/lab page can link students.
    path.write_text('{}\n')
print(json.dumps(dict(prior_positive_preserved=sum(bool(v.get('pid')) for v in prior.values()),
                      charter_allowed_dblp=sum(bool(v.get('pid')) for v in proposed.values()), held=len(held))))
