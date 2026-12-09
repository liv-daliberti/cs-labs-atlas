"""Plan and install the verified UMass inventory with exact source/preimage guards."""
import argparse
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess

import atlas_paths as P

ROOT = P.SCRATCH / 'umass-papers-20261209'
BRANCH = P.ROOT / 'worktrees/umass-papers-1209'
spec = importlib.util.spec_from_file_location('preservation', Path(__file__).resolve().parents[1] / 'four-schools-integrate-20261208/preservation.py')
preserve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preserve)


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def job_passed(job):
    out = subprocess.check_output(['sacct', '-n', '-P', '-j', str(job), '--format=JobIDRaw,State,ExitCode'], text=True)
    rows = [r.split('|') for r in out.splitlines() if r.split('|')[0] == str(job)]
    assert len(rows) == 1 and rows[0][1:3] == ['COMPLETED', '0:0'], rows


def runtime_check(commit, repo):
    subprocess.run(['git', '-C', str(repo), 'diff', '--exit-code', commit, 'HEAD', '--',
                    'tools', 'schemas', 'docs/RULES.md', 'schools', 'hierarchy/umass/reviewed'], check=True)


def check_controls(doc, landed):
    for r in doc['source_controls']:
        path = Path(r['canonical'] if landed else r['branch'])
        digest = selected_sha(path) if r.get('selection') else sha(path)
        assert path.is_file() and digest == r['sha256'], ('Source controls changed', path)


def selected_sha(path):
    rows = [r for r in read(path) if r.get('school') == 'umass']
    return hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def plan():
    assert P.overlay_main() is None
    receipt = read(ROOT / 'native-receipt.json')
    assert receipt['status'] == 'pass' and not receipt['preservation']['missing'] and receipt['schema']['violations'] == 0
    job_passed(receipt['native_job'])
    runtime_check(receipt['code_commit'], BRANCH)
    controls = []
    for row in read(ROOT / 'baseline-reviewed-inputs.json'):
        private = Path(row['path'])
        # Frozen shared and school files retain their logical path under each root.
        relative = private.relative_to(ROOT / 'private-umass')
        canonical, branch = P.CODE / relative, BRANCH / relative
        if not branch.exists():
            branch = canonical  # an untracked retained review is read from main
        assert sha(private) == row['sha256'], ('Frozen source changed', relative)
        if private.name == 'home-departments.json':
            digest = selected_sha(private)
            assert digest == selected_sha(canonical) == selected_sha(branch), ('UMass shared home decisions changed', relative)
            controls.append(dict(canonical=str(canonical), branch=str(branch), sha256=digest,
                                 selection='school:umass', frozen_whole_file_sha256=row['sha256']))
        else:
            assert row['sha256'] == sha(canonical) == sha(branch), ('Upstream review changed', relative)
            controls.append(dict(canonical=str(canonical), branch=str(branch), sha256=row['sha256']))
    for name in ('identity-bindings-school.json', 'openalex-identity-review.json'):
        private = ROOT / 'private-umass' / P.data(name, 'umass', root=BRANCH, layout='split').relative_to(BRANCH)
        branch = P.data(name, 'umass', root=BRANCH, layout='split')
        assert sha(private) == sha(branch)
        controls.append(dict(canonical=str(P.data(name, 'umass')), branch=str(branch), sha256=sha(branch)))
    baseline = read(ROOT / 'canonical-before/MANIFEST.json')
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    preimages = ROOT / ('delivery-preimages-' + stamp)
    preimages.mkdir()
    for name in baseline:
        shutil.copy2(P.data(name, 'umass'), preimages / name)
        assert sha(preimages / name) == sha(P.data(name, 'umass'))
    folder = Path(receipt['outputs']['pis.json']['path']).parent
    current = preserve.compare(preimages, folder, Path(receipt['outputs']['dblp-dump-persons-school.json.gz']['path']))
    assert not current['missing'], ('Would regress concurrent canonical facts', current['missing'])
    rows = []
    for name, item in receipt['outputs'].items():
        source, target = Path(item['path']), P.data(name, 'umass')
        assert source.resolve().is_relative_to((ROOT / 'private-umass').resolve()) and sha(source) == item['sha256']
        assert not target.is_symlink()
        if name == 'home-departments-school.json' and target.exists():
            assert sha(source) == sha(target), 'This paper batch cannot replace a concurrent home-department correction.'
        rows.append(dict(name=name, source=str(source), destination=str(target),
                         before=sha(target) if target.exists() else None, after=item['sha256']))
    result = dict(school='umass', native_job=receipt['native_job'], code_commit=receipt['code_commit'],
                  native_receipt_sha256=sha(ROOT / 'native-receipt.json'), source_controls=controls,
                  identity_review_sha256=sha(ROOT / 'identity-application.json'),
                  appointment_review_sha256=sha(ROOT / 'appointment-review.json'),
                  preimages=str(preimages), current_preservation=current, outputs=rows, canonical_writes=False)
    (ROOT / 'promotion-plan.json').write_text(json.dumps(result, indent=2) + '\n')
    check_controls(result, False)
    print(json.dumps(dict(outputs=len(rows), labs=receipt['labs'], labs_with_papers=receipt['labs_with_papers'], lab_paper_links=receipt['lab_paper_links'])))


def apply():
    doc = read(ROOT / 'promotion-plan.json')
    assert not doc['canonical_writes']
    assert sha(ROOT / 'native-receipt.json') == doc['native_receipt_sha256']
    assert sha(ROOT / 'identity-application.json') == doc['identity_review_sha256']
    assert sha(ROOT / 'appointment-review.json') == doc['appointment_review_sha256']
    job_passed(doc['native_job'])
    runtime_check(doc['code_commit'], P.CODE)
    check_controls(doc, True)
    for row in doc['outputs']:
        target = Path(row['destination'])
        assert not target.is_symlink() and (sha(target) if target.exists() else None) == row['before'], ('Preimage changed', row['name'])
        assert sha(row['source']) == row['after']
    backup = ROOT / 'promotion-backup'
    assert not backup.exists()
    backup.mkdir()
    for row in doc['outputs']:
        target = Path(row['destination'])
        if target.exists():
            shutil.copy2(target, backup / row['name'])
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + '.umass.tmp')
        assert not temp.exists()
        shutil.copy2(row['source'], temp)
        temp.replace(target)
        assert sha(target) == row['after']
    for before in (ROOT / 'canonical-before/umass', Path(doc['preimages'])):
        check = preserve.compare(before, P.data('pis.json', 'umass').parent, P.data('dblp-dump-persons-school.json.gz', 'umass'))
        assert not check['missing'], check['missing']
    doc.update(canonical_writes=True, applied_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), applied_commit=subprocess.check_output(['git', '-C', str(P.CODE), 'rev-parse', 'HEAD'], text=True).strip())
    (ROOT / 'promotion-receipt.json').write_text(json.dumps(doc, indent=2) + '\n')
    print('UMass native inventory installed; original and current canonical facts preserved.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    apply() if args.apply else plan()
