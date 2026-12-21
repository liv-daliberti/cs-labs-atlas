"""Record only independently approved CMU home decisions through the store API."""
import argparse
import hashlib
import json
from pathlib import Path

import atlas_paths as P
import census_overrides as CO
import evidence_store as E

AUTHOR = 'codex-epfl-stage06-20261219'
LAYER = 'home-department-decisions.json'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    temporary = path.with_suffix('.part')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def backup(directory):
    path, checksum, nbytes = E.backup_one('cmu', directory)
    return dict(path=str(path), sha256=checksum, bytes=nbytes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('proposal', 'approval', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    assert args.out.resolve().is_relative_to(P.SCRATCH.resolve())
    checkpoint = args.out.with_suffix('.checkpoint.json')
    assert not args.out.exists() and not checkpoint.exists()
    proposal, approval = (json.loads(path.read_text()) for path in (args.proposal, args.approval))
    assert approval['proposal_sha256'] == sha(args.proposal)
    assert approval['reviewer'] not in {AUTHOR, proposal['author']}
    assert approval['decision'] == 'approve_exact_home_repair'
    assert set(approval['approved_case_ids']) == {case['id'] for case in proposal['cases']}
    assert approval['expected_homes_canonical_sha256'] == proposal['expected_homes_canonical_sha256']
    bindings = list(proposal['input_bindings'].values()) + [proposal['source_fact_binding'], proposal['charter_binding'],
                                                            proposal['private_actual_generator_render_binding']]
    if proposal['census_additions_binding']:
        bindings.append(proposal['census_additions_binding'])
    bindings += proposal.get('generator_source_bindings', [])
    bindings += [proposal[key] for key in ('parent_proposal_binding', 'positive_fixed50_source_facts_binding',
                                          'prospective_fixed50_source_facts_binding') if proposal.get(key)]
    for binding in bindings:
        assert sha(Path(binding['path'])) == binding['sha256'], binding['path']
    assert digest(CO.section('cmu')) == proposal['census_overrides_object_sha256']
    assert not proposal['required_charter_home_label_additions_before_build']
    rendered = E.rendered('cmu')
    before = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in rendered.items()}
    local = json.loads(rendered[LAYER])
    rows = E.find('cmu', LAYER)
    for case in proposal['cases']:
        assert local.get(case['name']) == case['before_local_decision']
        matches = [row for row in rows if row[3] == case['name']]
        assert [row[0] for row in matches] == [row['id'] for row in case['active_store_preimages']]
        assert digest(local.get(case['name'])) == case['before_local_decision_sha256']
    backup_dir = args.out.parent / (args.out.stem + '.store-backups')
    assert not backup_dir.exists(), 'Preserve any earlier application backups'
    journal = dict(school='cmu', proposal_sha256=sha(args.proposal), approval_sha256=sha(args.approval),
                   before_managed_sha256=before,
                   backup_before=backup(backup_dir / 'before'), operations=[])
    save(checkpoint, journal)
    for operation in proposal['store_operations']:
        eid = E.record('cmu', LAYER, operation['record'], source=str(args.approval),
                       decided_by=AUTHOR, reviewed_by=approval['reviewer'],
                       supersede=operation['supersede'], entry_key=operation['entry_key'],
                       container=operation['container'],
                       note='Finite independently approved home source correction: ' + operation['case_id'])
        journal['operations'].append(dict(case_id=operation['case_id'], evidence_id=eid))
        save(checkpoint, journal)
    after = E.rendered('cmu')
    assert all(hashlib.sha256(text.encode()).hexdigest() == before[name] for name, text in after.items() if name != LAYER)
    current = json.loads(after[LAYER])
    for operation in proposal['store_operations']:
        assert current[operation['entry_key']] == operation['record']
    journal.update(exported_files=E.sync('cmu', root=Path.cwd()),
                   backup_after=backup(backup_dir / 'after'),
                   counts=proposal['counts'], unrelated_managed_layers_unchanged=True,
                   native_written=False, native_rebuilds=0,
                   expected_homes_canonical_sha256=proposal['expected_homes_canonical_sha256'])
    save(args.out, journal)
    print(json.dumps(dict(approved_home_operations=len(journal['operations']), native_written=False)))


if __name__ == '__main__':
    main()
