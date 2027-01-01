"""Assemble inputs for the existing scoped interim publisher, after ten pass.

This copies native inputs and metadata only. The normal publication commands
remain responsible for projection, validation, storage, build and deployment.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

import atlas_paths as P
from home_department_registry import merge_rows


PACKAGE = ('pis.json', 'students.json', 'lab_papers.jsonl.gz',
           'student_papers.jsonl.gz', 'report.json')


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observation', type=Path, required=True)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--old-inputs', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    observation = read(args.observation)
    targets = observation['schools']
    if len(targets) != 10 or len(set(targets)) != 10:
        parser.error('Exactly ten distinct schools must pass before assembly')
    for school in targets:
        result = observation['results'][school]
        gates = result['gates']
        if (not result.get('stable_guarded_inputs')
                or not result.get('complete_stage06')
                or set(gates) != set(map(str, range(7)))
                or any(g.get('gate') != 'pass' or g.get('open') != 0
                       or g.get('waiver') for g in gates.values())):
            parser.error(school + ': all Stages 0–6 must pass without waivers')
    if args.out.exists():
        parser.error('Refusing to overwrite frozen publication inputs')

    config = read(args.site / 'deployment/interim.json')
    old_manifest = args.old_inputs / 'MANIFEST.json'
    if digest(old_manifest) != config['inputManifestSha256']:
        parser.error('Retained inputs do not match the current published baseline')
    old = read(old_manifest)
    schools = old['schools']
    if len(schools) != 105 or not set(targets) <= set(schools):
        parser.error('Cohort does not belong to the complete retained school set')

    guards = {}
    copies = {}

    def read_guarded(source, expected=None):
        source = Path(source)
        body = source.read_bytes()
        value = hashlib.sha256(body).hexdigest()
        if expected is not None and value != expected:
            raise ValueError('Changed metadata: ' + str(source))
        guards[str(source)] = value
        return json.loads(body)

    def capture(source, destination, expected=None):
        source = Path(source)
        before = digest(source)
        if expected is not None and before != expected:
            raise ValueError('Changed input: ' + str(source))
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        if digest(source) != before or digest(destination) != before:
            raise ValueError('Input changed during capture: ' + str(source))
        guards[str(source)] = before
        copies[str(destination.relative_to(args.out))] = {
            'source': str(source), 'sha256': before,
            'bytes': destination.stat().st_size,
        }

    def retained(name, destination):
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Invalid retained manifest path')
        metadata = old['files'][name]
        source = args.old_inputs / relative
        if source.stat().st_size != metadata['bytes']:
            raise ValueError('Retained input size changed: ' + name)
        capture(source, destination, metadata['sha256'])

    # Check every original native/audit binding before creating any output.
    for school in targets:
        for item in observation['results'][school]['guarded_inputs'].values():
            path = Path(item['path'])
            if item.get('missing'):
                if path.exists():
                    raise ValueError('Previously missing input appeared: ' + str(path))
            elif digest(path) != item['sha256']:
                raise ValueError('School changed after gate observation: ' + str(path))

    args.out.mkdir(parents=True)
    hierarchy = args.out / 'hierarchy'
    shared_path = P.data('home-departments.json')
    shared_homes = read_guarded(shared_path)
    old_homes = read_guarded(
        args.old_inputs / 'hierarchy/home-departments.json',
        old['files']['hierarchy/home-departments.json']['sha256'])
    old_zero = args.old_inputs / 'hierarchy/zero-paper-review.json'
    zero = read_guarded(old_zero, old['files']['hierarchy/zero-paper-review.json']['sha256'])
    new_zero_path = P.data('zero-paper-review.json')
    new_zero = read_guarded(new_zero_path)
    for school in schools:
        # These are logical publisher-input names, not live research paths.
        output = hierarchy / school
        for name in PACKAGE:
            destination = output / 'derived' / name
            if school in targets:
                source = P.data(name, school)
                expected = observation['results'][school]['guarded_inputs'][str(source)]['sha256']
                capture(source, destination, expected)
            else:
                retained(f'hierarchy/{school}/{name}', destination)  # route-ok: frozen publisher manifest key, not a live research path
        if school in targets:
            home_path = P.data('home-departments-school.json', school)
            homes = merge_rows(shared_homes, read_guarded(home_path), school)
            zero[school] = new_zero.get(school, {})
            capture(P.SCHOOL_CONFIGS / (school + '.toml'),
                    args.out / 'schools' / (school + '.toml'))
        else:
            homes = [row for row in old_homes if row.get('school') == school]
            retained(f'charters/{school}.toml',
                     args.out / 'schools' / (school + '.toml'))
        write(output / 'derived/home-departments.json', homes)
        for name, destination in (
            ('copies.json', output / 'derived/copies.json'),
            ('paper-code.json', output / 'reports/paper-code.json'),
        ):
            if school in targets:
                source = (P.data(name, school) if name == 'copies.json'
                          else P.school_part(school, 'reports') / name)
                if source.is_file():
                    capture(source, destination)
            else:
                key = ('copies/' if name == 'copies.json' else 'paper-code/') + school + '.json'
                if key in old['files']:
                    retained(key, destination)
        website_key = f'hierarchy/{school}/lab-websites.json'  # route-ok: frozen publisher manifest key, not a live research path
        if school in targets:
            website = P.data('lab-websites.json', school)
            if website.is_file():
                capture(website, output / 'lab-websites.json')
        elif website_key in old['files']:
            retained(website_key, output / 'lab-websites.json')
        for name in ('gap-evidence.json', 'gate-exceptions.json', 'publication-holds.json'):
            key = f'hierarchy/{school}/{name}'  # route-ok: frozen publisher manifest key, not a live research path
            destination = output / 'reviewed' / name
            if school in targets:
                source = P.school_part(school, 'reviewed') / name
                if source.is_file():
                    capture(source, destination)
            elif key in old['files']:
                retained(key, destination)
        if school in targets:
            for report in sorted(P.school_part(school, 'reports').glob('STAGE-*.md')):
                capture(report, output / 'reports' / report.name)
        else:
            prefix = f'hierarchy/{school}/reports/STAGE-'  # route-ok: frozen publisher manifest key, not a live research path
            for key in old['files']:
                if key.startswith(prefix) and key.endswith('.md'):
                    retained(key, output / 'reports' / Path(key).name)
    write(hierarchy / 'reviewed/zero-paper-review.json', zero)
    for name in ('zero_paper_ledger.py', 'atlas_paths.py'):
        capture(P.TOOLS / name, args.out / 'tools' / name)
    for source, expected in guards.items():
        if digest(source) != expected:
            raise ValueError('Input changed while assembling cohort: ' + source)
    receipt = {
        'schema': 1, 'kind': 'verified-cohort-native-staging',
        'observedAt': datetime.now(timezone.utc).isoformat(),
        'retainedInputManifestSha256': config['inputManifestSha256'],
        'cohortObservationSha256': digest(args.observation),
        'schools': schools, 'targetSchools': targets,
        'protocolStagesVerified': list(range(7)),
        'retainedSchools': [s for s in schools if s not in targets],
        'files': copies, 'scientificReviewComplete': False,
        'scientificWrites': 0, 'priorAcceptanceTransferred': False,
        'policy': 'Ten exact canonical protocol completions; other schools retain their published scientific bytes. Normal publication gates remain required.',
    }
    write(args.out / 'metadata-snapshot.json', receipt)
    print(json.dumps({'assembled': str(args.out), 'targetSchools': targets,
                      'retainedSchools': len(schools) - len(targets),
                      'uploadPending': True, 'published': False}))


if __name__ == '__main__':
    main()
