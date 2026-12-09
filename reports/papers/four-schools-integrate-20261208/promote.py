"""Plan and apply the four reviewed native inventories with complete preimage guards."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import atlas_paths as P
from preservation import compare

SCHOOLS = ('upenn', 'uci', 'ucla', 'technion')
ROOT = P.SCRATCH / 'four-schools-integrate-20261208'
BRANCH = P.ROOT / 'worktrees/four-schools-integrate-1208'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def job_passed(job):
    result = subprocess.check_output(['sacct', '-n', '-P', '-j', str(job),
                                      '--format=JobIDRaw,State,ExitCode'], text=True)
    exact = [r.split('|') for r in result.splitlines() if r.split('|')[0] == str(job)]
    assert len(exact) == 1 and exact[0][1:3] == ['COMPLETED', '0:0'], (job, exact)


def plan():
    assert P.overlay_main() is None, 'Use canonical data routes for delivery.'
    baseline = read(ROOT / 'canonical-before/MANIFEST.json')
    independent = BRANCH / 'reports/papers/four-schools-integrate-20261208/independent-identity-review.json'
    audit = read(independent)
    rows, receipts, delivery_baselines, concurrent_updates = [], {}, {}, {}
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    baseline_folder = ROOT / ('delivery-preimages-' + stamp)
    for school in SCHOOLS:
        review = audit[school]
        assert review['reviewer'] != review['source_worker']
        assert not review['mechanical_failures'] and len(review['verdicts']) == 50
        assert all(r['verdict'] == 'pass' for r in review['verdicts'])
        receipt_path = ROOT / f'{school}-rebuild-receipt.json'
        receipt = read(receipt_path)
        assert receipt['status'] == 'pass' and not receipt['missing_facts']
        assert receipt['schema']['violations'] == 0
        job_passed(receipt['native_job'])
        # Report/helper-only commits may follow the build; its runtime must be identical.
        subprocess.run(['git', '-C', str(BRANCH), 'diff', '--exit-code', receipt['code_commit'], 'HEAD',
                        '--', 'tools', 'schemas', 'docs/RULES.md', 'schools',
                        'hierarchy/' + school + '/reviewed'], check=True)
        current_folder = baseline_folder / school
        current_folder.mkdir(parents=True)
        before_hashes = {name: sha(P.data(name, school)) for name in baseline[school]}
        for name in baseline[school]:
            shutil.copy2(P.data(name, school), current_folder / name)
        assert before_hashes == {name: sha(P.data(name, school)) for name in baseline[school]}, ('Canonical changed during plan', school)
        assert before_hashes == {name: sha(current_folder / name) for name in baseline[school]}
        delivery_baselines[school] = dict(folder=str(current_folder), hashes=before_hashes)
        changed = [name for name, item in baseline[school].items() if before_hashes[name] != item['sha256']]
        if changed:
            concurrent_updates[school] = dict(changed_files=changed, meaning='Current canonical update is retained only after complete fact-set comparison with the candidate.')
        folder = Path(receipt['outputs']['pis.json']['path']).parent
        preservation = compare(ROOT / 'canonical-before' / school, folder,
                               Path(receipt['outputs']['dblp-dump-persons-school.json.gz']['path']))
        assert not preservation['missing'], ('Missing admitted facts', school)
        assert preservation['source_supported_publication_date_updates'] == receipt['source_supported_publication_date_updates']
        current_preservation = compare(current_folder, folder, Path(receipt['outputs']['dblp-dump-persons-school.json.gz']['path']))
        assert not current_preservation['missing'], ('Candidate would regress concurrent canonical facts', school, current_preservation['missing'])
        delivery_baselines[school]['preservation'] = current_preservation
        receipts[school] = dict(path=str(receipt_path), sha256=sha(receipt_path),
                               labs=receipt['labs'], labs_with_papers=receipt['labs_with_papers'],
                               lab_paper_links=receipt['lab_paper_links'], native_job=receipt['native_job'],
                               code_commit=receipt['code_commit'])
        for name, item in receipt['outputs'].items():
            source = Path(item['path'])
            assert source.resolve().is_relative_to((ROOT / f'private-{school}').resolve())
            assert sha(source) == item['sha256'], ('Candidate changed', school, name)
            target = P.data(name, school)
            assert not target.is_symlink(), ('Refusing canonical output symlink', target)
            rows.append(dict(school=school, name=name, source=str(source), destination=str(target),
                             before=sha(target) if target.exists() else None, after=item['sha256']))
    destinations = [r['destination'] for r in rows]
    assert len(destinations) == len(set(destinations)), 'Output aliases require explicit reconciliation.'
    result = dict(prepared_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  independent_review=dict(path=str(independent), sha256=sha(independent)),
                  receipts=receipts, outputs=rows, delivery_baselines=delivery_baselines,
                  concurrent_updates=concurrent_updates, canonical_writes=False)
    (ROOT / 'promotion-plan.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({s: {k: v for k, v in r.items() if k in ('labs', 'labs_with_papers', 'lab_paper_links', 'native_job')}
                      for s, r in receipts.items()}))


def apply():
    doc = read(ROOT / 'promotion-plan.json')
    assert not doc['canonical_writes']
    review = doc['independent_review']
    assert sha(review['path']) == review['sha256']
    # Sources must have landed, including corrections to the two producer rationales.
    for school in SCHOOLS:
        for name in ('identity-bindings-school.json', 'openalex-identity-review.json', 'post-snapshot-works.json'):
            branch_path = P.data(name, school, root=BRANCH, layout='split')
            assert branch_path.read_bytes() == P.data(name, school).read_bytes(), ('Sources not landed', school, name)
        receipt = doc['receipts'][school]
        assert sha(receipt['path']) == receipt['sha256']
        job_passed(receipt['native_job'])
        subprocess.run(['git', '-C', str(P.CODE), 'diff', '--exit-code', receipt['code_commit'], 'HEAD',
                        '--', 'tools', 'schemas', 'docs/RULES.md', 'schools',
                        'hierarchy/' + school + '/reviewed'], check=True)
        subprocess.run(['git', '-C', str(P.CODE), 'diff', '--exit-code',
                        '--', 'tools', 'schemas', 'docs/RULES.md', 'schools',
                        'hierarchy/' + school + '/reviewed'], check=True)
    for row in doc['outputs']:
        target = Path(row['destination'])
        assert not target.is_symlink()
        assert (sha(target) if target.exists() else None) == row['before'], ('Canonical preimage changed', row)
        assert sha(row['source']) == row['after'], ('Frozen candidate changed', row)
    backup = ROOT / 'promotion-backup'
    assert not backup.exists(), 'Retain prior delivery history and use a new plan for any later delivery.'
    backup.mkdir()
    for row in doc['outputs']:
        target = Path(row['destination'])
        if target.exists():
            saved = backup / row['school'] / row['name']
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, saved)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + '.four-school.tmp')
        assert not temp.exists()
        shutil.copy2(row['source'], temp)
        temp.replace(target)
        assert sha(target) == row['after']
    for school in SCHOOLS:
        preservation = compare(ROOT / 'canonical-before' / school, P.data('pis.json', school).parent,
                               P.data('dblp-dump-persons-school.json.gz', school))
        assert not preservation['missing'], ('Post-delivery preservation failed', school)
        current_preservation = compare(Path(doc['delivery_baselines'][school]['folder']),
                                       P.data('pis.json', school).parent, P.data('dblp-dump-persons-school.json.gz', school))
        assert not current_preservation['missing'], ('Concurrent canonical facts lost', school)
    result = dict(doc, canonical_writes=True, installed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  backup=str(backup), all_output_hashes_verified=True, all_original_paper_identifiers_preserved=True,
                  all_other_admitted_facts_preserved=True,
                  source_supported_publication_date_updates={school: read(doc['receipts'][school]['path'])['source_supported_publication_date_updates'] for school in SCHOOLS})
    (ROOT / 'promotion-receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Installed all four inventories; every output hash and original identifier verified; exact publication redatings documented.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--plan', action='store_true')
    mode.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    plan() if args.plan else apply()
