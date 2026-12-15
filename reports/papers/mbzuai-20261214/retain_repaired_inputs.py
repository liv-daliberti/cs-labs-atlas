"""Retain exact verified repair inputs on the branch, keeping accuracy held."""
import datetime
import hashlib
import json
import os
import shutil
from pathlib import Path

import atlas_paths as P

out = Path(os.environ['MBZUAI_REPORT']) / 'repair-r2'
private = Path(os.environ['MBZUAI_PRIVATE_ROOT']).resolve()
branch = Path(os.environ['MBZUAI_WORKTREE']).resolve()
assert P.CODE.resolve() == private and branch != private
verification = json.loads((out / 'final-private-verification.json').read_text())
assert verification['source_class_summary']['complete_publisher_class']
assert not verification['source_class_summary']['diagnostic_pilot']
assert not verification['unexplained_removed_claims'] and not verification['unrepaired_prior_failed_cases']
assert verification['pis'] == 109 and not verification['paper_accuracy_accepted']
for name, sha in verification['native_hashes'].items():
    assert hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest() == sha
for name in ['identity-bindings-school.json', 'census-overrides-school.json', 'faculty-periods.json', 'lab-websites.json']:
    actual = hashlib.sha256(P.data(name, 'mbzuai').read_bytes()).hexdigest()
    assert actual == verification['reviewed_hashes'][name]
    assert actual == hashlib.sha256((branch / P.reviewed_rel('mbzuai', name)).read_bytes()).hexdigest(), (name, 'review unchanged pre-existing source inputs before landing')
copied = {}
for name in ['publication-date-review.json', 'paper-claim-review.json', 'publisher-publications.json']:
    source = P.data(name, 'mbzuai')
    assert source.resolve().is_relative_to(private) and source.stat().st_size <= 5 << 20
    target = branch / P.reviewed_rel('mbzuai', name)
    if target.exists():
        assert target.read_bytes() == source.read_bytes(), 'Do not overwrite a different branch repair.'
    else:
        shutil.copy2(source, target)
    copied[name] = hashlib.sha256(target.read_bytes()).hexdigest()
path = branch / P.reviewed_rel('mbzuai', 'labpage-acceptance.json')
acceptance = json.loads(path.read_text())
assert acceptance['papers']['accepted'] is False
assert acceptance['papers']['population_sha256'] == '24c01991492036547be9b1fdaaf255ec84f7732d86394e6185d4c8d6bfcdf344'
assert path.read_bytes() == P.data('labpage-acceptance.json', 'mbzuai').read_bytes()
repair_hold = dict(population_sha256=verification['paper_population_sha256'],
    status='rebuilt_after_source_class_rework_awaiting_fresh_independent_review',
    at_utc=datetime.datetime.now(datetime.UTC).isoformat(), pis=verification['pis'],
    pi_paper_links=verification['pi_paper_links'], distinct_papers=verification['unique_papers'],
    known_prior_failures_repaired_or_held=True, source_class_summary=verification['source_class_summary'])
(out / 'repair-accuracy-hold.json').write_text(json.dumps(dict(original_failed_audit=acceptance,
    repaired_population=repair_hold, accepted=False), ensure_ascii=False, indent=2) + '\n')
(out / 'retained-branch-inputs.json').write_text(json.dumps(dict(reviewed_hashes=copied,
    acceptance_held=True, preserved_failed_population_sha256=acceptance['papers']['population_sha256'],
    repaired_population_sha256=verification['paper_population_sha256']), indent=2) + '\n')
print(json.dumps(dict(retained=list(copied), accuracy_accepted=False)), flush=True)
