"""Prepare an independently reviewed WashU repair in a new private overlay only."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import sqlite3
import subprocess


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def checked(ref):
    path = Path(ref['path']).resolve()
    if sha(path) != ref['sha256']:
        raise ValueError('Changed approved source or receipt: ' + str(path))
    return path


def approval(plan_path, review_path, review_sha):
    if sha(review_path) != review_sha:
        raise ValueError('Independent review hash mismatch')
    plan, review = read(plan_path), read(review_path)
    if (plan['school'] != 'washu' or review['school'] != 'washu'
            or review['verdict'] != 'pass' or review.get('operative_inputs_approved') is not True
            or review.get('canonical_promotion_approved') is not False
            or not review.get('reviewer') or review['reviewer'] == plan['worker']
            or checked(review['proposal']) != plan_path.resolve()):
        raise ValueError('A separate worker must approve these exact private scientific operations')
    keys = [(op['logical'], op['person']) for op in plan['operations']]
    expected = {(name, person) for name in ('census-additions.json', 'census-overrides-school.json')
                for person in ('Philip R. O. Payne', 'Hua Li')}
    if len(keys) != 4 or set(keys) != expected:
        raise ValueError('Expected exactly the complete two-person, two-file repair')
    checked(plan['source_packet'])
    return plan


def freeze_links(directory):
    """Copy selected reviewed inputs before any other school can change them."""
    for path in sorted(directory.rglob('*')):
        if path.is_symlink() and path.is_file():
            raw = path.read_bytes()
            path.unlink()
            path.write_bytes(raw)


def source_refs(value, scratch, found):
    if isinstance(value, dict):
        for key in ('original', 'path', 'cache'):
            name = value.get(key)
            if isinstance(name, str) and value.get('sha256'):
                path = Path(name)
                if key == 'cache' and name.startswith('scratch/'):
                    path = scratch / name.removeprefix('scratch/')
                if not path.is_absolute():
                    raise ValueError('Unresolved original path: ' + name)
                path = path.resolve()
                if path in found and found[path] != value['sha256']:
                    raise ValueError('Conflicting source hashes: ' + name)
                found[path] = value['sha256']
        for child in value.values():
            source_refs(child, scratch, found)
    elif isinstance(value, list):
        for child in value:
            source_refs(child, scratch, found)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--review-sha256', required=True)
    parser.add_argument('--private-root', type=Path,
                        help='New candidate root under project scratch; existing candidates are never reused')
    args = parser.parse_args()
    plan = approval(args.plan, args.review, args.review_sha256)
    if not os.environ.get('SLURM_JOB_ID'):
        raise ValueError('Private preparation runs on a compute node')
    runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'),
                   run_name='trusted_school_web_bootstrap')
    import atlas_paths as P
    import evidence_store as E
    import overlay_root as O

    originals = {}
    source_refs(plan, P.SCRATCH, originals)
    source_refs(read(checked(plan['source_packet'])), P.SCRATCH, originals)
    for path, expected in originals.items():
        if sha(path) != expected:
            raise ValueError('Reviewed original changed: ' + str(path))
    checkout = Path(os.environ['SNAPSHOT_REPO']).resolve()
    commit = os.environ['CS_ATLAS_SNAPSHOT_COMMIT']
    def clean_checkout():
        head = subprocess.check_output(['git', '-C', str(checkout), 'rev-parse', 'HEAD'], text=True).strip()
        dirty = subprocess.check_output(['git', '-C', str(checkout), 'diff', '--name-only', 'HEAD'], text=True)
        if head != commit or dirty.strip():
            raise ValueError('Private overlay checkout changed from the submitted clean commit')
    clean_checkout()
    original = {Path(p): h for p, h in plan['preimages'].items()}
    if any(sha(p) != h for p, h in original.items()):
        raise ValueError('Canonical reviewed preimages changed; re-review the actual repair')
    base = (args.private_root or P.SCRATCH / 'og40-gap-source-20261211/washu/private-native').resolve()
    if P.SCRATCH.resolve() not in base.parents:
        raise ValueError('Private candidate root must remain under project scratch')
    base.mkdir(parents=True, exist_ok=True)
    output = base / ('candidate-' + os.environ['SLURM_JOB_ID'])
    output.mkdir()
    view, _ = O.build('washu', output / 'view', worktree=checkout, private=True)
    freeze_links(P.reviewed_path('census-additions.json', 'washu', code=view).parent)
    freeze_links(view / 'hierarchy/reviewed')
    documents, targets, expected_documents = {}, {}, {}
    for logical in ('census-additions.json', 'census-overrides-school.json'):
        target = P.reviewed_path(logical, 'washu', code=view)
        if output.resolve() not in target.parent.resolve().parents or target.is_symlink():
            raise ValueError('A scientific target escaped the new private overlay')
        targets[logical], documents[logical] = target, read(target)
        canonical = P.data(logical, 'washu')
        if original.get(canonical) != sha(canonical):
            raise ValueError('Canonical document is not an approved complete preimage')
        expected_documents[logical] = read(canonical)
    operative_input_states = []
    for op in plan['operations']:
        expected = expected_documents[op['logical']]
        prior = next(r for r in expected if r['name'] == op['person']) if isinstance(expected, list) else expected[op['person']]
        if prior != op['before']:
            raise ValueError('Approved operation does not match complete preimage: ' + op['person'])
        if isinstance(expected, list):
            expected[expected.index(prior)] = op['after']
        else:
            expected[op['person']] = op['after']
        doc = documents[op['logical']]
        row = next(r for r in doc if r['name'] == op['person']) if isinstance(doc, list) else doc[op['person']]
        if row != op['before'] and row != op['after']:
            raise ValueError('Private input differs from both approved images: ' + op['person'])
        operative_input_states.append(dict(logical=op['logical'], person=op['person'],
                                           selected='approved_postimage' if row == op['after'] else 'approved_preimage'))
        if isinstance(doc, list):
            doc[doc.index(row)] = op['after']
        else:
            doc[op['person']] = op['after']
    if documents != expected_documents:
        raise ValueError('Private documents differ outside the exact approved operations')
    # Every complete document is checked before the first private scientific write.
    for logical, target in targets.items():
        target.write_text(json.dumps(documents[logical], ensure_ascii=False, indent=1) + '\n')
    admitted = output / 'admitted'
    admitted.mkdir()
    for logical in ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
                    'report.json', 'census-faculty.json'):
        source = P.data(logical, 'washu')
        if source.exists():
            shutil.copy2(source, admitted / logical)
    evidence = output / 'stores'
    evidence.mkdir()
    store = E.store_path('washu')
    if store.exists():
        dest = evidence / 'washu' / store.name
        dest.parent.mkdir()
        with closing(sqlite3.connect(store.as_uri() + '?mode=ro', uri=True)) as src, \
                closing(sqlite3.connect(dest)) as dst:
            src.backup(dst)
    clean_checkout()
    if any(sha(p) != h for p, h in original.items()) or O.verify(view, 'washu'):
        raise ValueError('Canonical scientific inputs or native outputs changed during preparation')
    receipt = dict(school='washu', code_commit=commit, view=str(view), evidence_dir=str(evidence),
                   plan=dict(path=str(args.plan.resolve()), sha256=sha(args.plan)),
                   review=dict(path=str(args.review.resolve()), sha256=args.review_sha256),
                   canonical_unchanged=True, private_only=True,
                   operative_input_states=operative_input_states,
                   verified_source_files={str(p): h for p, h in originals.items()},
                   reviewed_outputs={n: dict(path=str(p), sha256=sha(p)) for n, p in targets.items()})
    (output / 'preparation.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
