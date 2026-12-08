"""Apply an inspected, hash-bound subset of stock automatic proposals privately."""
import argparse
import copy
import datetime
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import census_overrides as CO


def apply(school, selection):
    root = P.SCRATCH / 'ucla-technion-papers-20261208'
    private = (root / f'private-{school}').resolve()
    proposal_path = P.data('openalex-identity-proposals.json', school)
    content = proposal_path.read_bytes()
    chosen = json.loads(selection.read_text())
    assert chosen['proposal_sha256'] == hashlib.sha256(content).hexdigest()
    proposed = json.loads(content)['auto']
    target = P.data_w('openalex-identity-review.json', school)
    assert target.resolve().is_relative_to(private) and not target.is_symlink()
    original = json.loads(target.read_text()) if target.exists() else {'school': school, 'decisions': {}}
    result = copy.deepcopy(original)
    assert result.setdefault('school', school) == school
    decisions = result.setdefault('decisions', {})
    receipt_path = root / f'{school}-auto-application.json'
    prior = json.loads(receipt_path.read_text()) if receipt_path.exists() else {}
    prior_applied = prior.get('applied', {}) if prior.get('proposal_sha256') == chosen['proposal_sha256'] else {}
    overrides = CO.section(school)
    applied, skipped = {}, {}
    for name in chosen['names']:
        entry = proposed[name]
        override = overrides.get(name) or {}
        ids = {value.rsplit('/', 1)[-1] for value in entry.get('openalex', [])}
        rejected = {str(value).rsplit('/', 1)[-1] for field in ('not_openalex', 'mixed_openalex') for value in override.get(field) or []}
        if name in prior_applied and decisions.get(name) == prior_applied[name] == entry:
            applied[name] = copy.deepcopy(entry)
        elif name in decisions:
            skipped[name] = 'existing reviewed decision retained exactly'
        elif override.get('no_identity') or override.get('no_papers') or override.get('blocked_clusters') or ids & rejected:
            skipped[name] = 'existing hold, rejected identifier or mixed-cluster review retained'
        else:
            assert entry.get('auto') and entry.get('openalex')
            decisions[name] = copy.deepcopy(entry)
            applied[name] = copy.deepcopy(entry)
    for name, entry in original.get('decisions', {}).items():
        assert result['decisions'][name] == entry
    before_path = root / f'{school}-oa-review-before-auto.json'
    if not before_path.exists():
        before_path.write_text(json.dumps(original, ensure_ascii=False, indent=2) + '\n')
    target.write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n')
    receipt = dict(school=school, measured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   status='Selected stock automatic proposals in private trial; independent identity review remains open',
                   proposal_sha256=chosen['proposal_sha256'], private_target=str(target),
                   prior_decisions_preserved=len(json.loads(before_path.read_text()).get('decisions', {})), applied=applied, skipped=skipped)
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(school=school, applied=len(applied), skipped=len(skipped), prior_preserved=receipt['prior_decisions_preserved'])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school', choices=['ucla', 'technion'])
    parser.add_argument('--selection', type=Path, required=True)
    args = parser.parse_args()
    apply(args.school, args.selection)
