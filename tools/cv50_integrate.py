"""Persist source-qualified CV50 observations and rebuild canonical packages.

Normal native admission decides retention. Existing recovery inputs and database
observations are preserved. Package writes follow a successful isolated build
against current canonical reviewed inputs and package schema validation.
"""
import argparse
import collections
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess

import atlas_paths as P
import cv50_recovery as R
from dblp_recover import bare_key

DEST = R.OUT / 'integrated'
PACKAGE = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz', 'report.json')


def rows(file):
    return [json.loads(line) for line in gzip.open(file, 'rt')] if file.exists() else []


def source_ids(row, kind):
    values = {row['evidence'].get('oa')}
    values.add('https://dblp.org/rec/' + bare_key(row['dblp_key']) if kind == 'dblp' else row['key'])
    if row.get('doi'):
        values.add('doi:' + R.ndoi(row['doi']))
    return values - {None, ''}


def admitted_inputs(school):
    additions = rows(R.OUT / 'native' / school / 'admitted-additions.jsonl.gz')
    bypi = collections.defaultdict(set)
    for row in additions:
        bypi[row['pi']].update(R.edition_ids(row))
    selected = {}
    for kind in ('dblp', 'labpage'):
        proposed = rows(P.data(f'{kind}-recovered.jsonl.gz', school, root=R.OUT / 'inputs', layout='flat'))
        selected[kind] = [row for row in proposed if source_ids(row, kind) & bypi[row['pi']]]
    supported = collections.defaultdict(set)
    for kind, values in selected.items():
        for row in values:
            supported[row['pi']].update(source_ids(row, kind))
    if any(not R.edition_ids(row) & supported[row['pi']] for row in additions):
        raise ValueError(school + ': admitted addition lacks an exact proposed source identifier')
    return selected


def qualified_inputs(school):
    """Source-qualified observations; the ensuing normal build decides admission."""
    root = R.OUT / 'qualified-inputs'
    manifest = json.loads((root / 'qualification.json').read_text())
    selected = {}
    for kind in ('dblp', 'labpage'):
        file = P.data(kind + '-recovered.jsonl.gz', school, root=root, layout='flat')
        expected = manifest['files'][school + '/' + kind]
        if hashlib.sha256(file.read_bytes()).hexdigest() != expected['sha256']:
            raise ValueError('Qualified recovery input changed: ' + school + '/' + kind)
        selected[kind] = rows(file)
        if len(selected[kind]) != expected['rows']:
            raise ValueError('Qualified recovery count changed')
    return selected


def merge(existing, proposed, keyfield):
    """Preserve existing rows verbatim; insert each new PI/source pair once."""
    result = list(existing)
    keys = {(row['pi'], row[keyfield]) for row in existing}
    inserted = []
    for row in proposed:
        key = row['pi'], row[keyfield]
        if key not in keys:
            keys.add(key); result.append(row); inserted.append(row)
    return result, inserted


def persist(school, kind, proposed, directory):
    import dblp_recover
    import labpage_recover
    file = P.data_w(f'{kind}-recovered.jsonl.gz', school)
    merged, inserted = merge(rows(file), proposed, 'dblp_key' if kind == 'dblp' else 'key')
    if not inserted:
        return 0
    backup = directory / 'input-backups'
    backup.mkdir(exist_ok=True)
    if file.exists() and not (backup / file.name).exists():
        shutil.copy2(file, backup / file.name)
    database = P.data_w(f'{kind}-recover.sqlite', school)
    if database.exists() and not (backup / database.name).exists():
        with sqlite3.connect(database) as src, sqlite3.connect(backup / database.name) as dst:
            src.backup(dst)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    c = dblp_recover.db(school) if kind == 'dblp' else labpage_recover.db(school)
    try:
        for row in inserted:
            ev = row['evidence']
            if kind == 'dblp':
                c.execute('insert or ignore into tries values(?,?,?,?,?,?,?,?,?,?)',
                          (row['pi'], row['dblp_key'], 'cv50_20261207', ev.get('url'), 'ok',
                           ev.get('pdf_sha256'), None, 1, json.dumps(ev, ensure_ascii=False), now))
            else:
                c.execute('insert or ignore into accepted values(?,?,?,?)',
                          (row['pi'], row['key'], json.dumps(row, ensure_ascii=False), now))
        c.commit()
    finally:
        c.close()
    temporary = file.with_name(file.name + '.cv50.tmp')
    with P.gzip_text(temporary) as stream:
        for row in merged:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    os.replace(temporary, file)
    return len(inserted)


def fingerprint(school):
    import provenance
    value = provenance.block(school)
    result = R.scientific_provenance(value, school)
    result['recoveries'] = {str(P.data(f'{kind}-recovered.jsonl.gz', school)):
                            provenance.sha256(P.data(f'{kind}-recovered.jsonl.gz', school))
                            for kind in ('dblp', 'labpage') if P.data(f'{kind}-recovered.jsonl.gz', school).exists()}
    local_people = P.data('dblp-dump-persons-school.json.gz', school)
    result['local_dblp'] = provenance.sha256(local_people) if local_people.exists() else None
    result['all_reviewed'] = {str(file): provenance.sha256(file)
                              for directory in (P.school_part(school, 'reviewed'), P.data('census-overrides.json').parent)
                              for file in sorted(directory.glob('*.json'))}
    return result


def validate_package(school, built):
    import schema_check
    schemas = Path(__file__).resolve().parents[1] / 'schemas'
    for name in PACKAGE:
        schema = schemas / (name.split('.')[0] + '.schema.json')
        if schema.exists():
            errors = schema_check.validate_file(built / name, json.loads(schema.read_text()))
            if errors:
                raise ValueError((school, name, errors[:3]))


def apply(school):
    directory = DEST / school
    directory.mkdir(parents=True, exist_ok=True)
    receipt = directory / 'result.json'
    if receipt.exists():
        return json.loads(receipt.read_text())
    selected = qualified_inputs(school) if os.environ.get('CV50_QUALIFIED_INPUTS') == '1' else admitted_inputs(school)
    if not any(selected.values()):
        result = dict(school=school, status='no_new_native_admissions', labs=[])
    else:
        baseline = directory / 'canonical-before'
        baseline.mkdir(exist_ok=True)
        for name in PACKAGE:
            file = P.data(name, school)
            if file.exists() and not (baseline / name).exists():
                shutil.copy2(file, baseline / name)
        inserted = {kind: persist(school, kind, values, directory) for kind, values in selected.items()}
        before = fingerprint(school)
        target = directory / 'current-build'
        env = dict(os.environ, CS_ATLAS_CODE=str(P.CODE), PI_HIERARCHY_OUT=str(target))
        with (directory / 'build.log').open('w') as log:
            subprocess.run([str(P.PY), '-c', 'from pihier.build import build; build(' + repr(school) + ')'],
                           env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        if before != fingerprint(school):
            raise RuntimeError(school + ': canonical scientific inputs changed during rebuild')
        built = target / school
        validate_package(school, built)
        old = collections.defaultdict(list); new = collections.defaultdict(list)
        for file, groups in ((baseline / 'lab_papers.jsonl.gz', old), (built / 'lab_papers.jsonl.gz', new)):
            for row in rows(file):
                groups[row['pi']].append(row)
        labs = []
        added = []
        for p in R.packets():
            if p['school'] != school:
                continue
            pi = p['pi']
            additions = R.new_paper_rows(old[pi], new[pi])
            source_keys = set().union(*(source_ids(r, k) for k, values in selected.items() for r in values if r['pi'] == pi))
            recovered = [r for r in additions if R.edition_ids(r) & source_keys]
            added += [dict(r, cv50_rank=p['rank']) for r in recovered]
            labs.append(dict(rank=p['rank'], school=school, pi=pi, native_before=len(old[pi]), native_after=len(new[pi]),
                             recovered_new_distinct=len(recovered), total_refresh_additions=len(additions)))
        for name in PACKAGE:
            destination = P.data_w(name, school)
            temporary = destination.with_name(destination.name + '.cv50.tmp')
            shutil.copy2(built / name, temporary)
            os.replace(temporary, destination)
        with P.gzip_text(directory / 'added-papers.jsonl.gz') as stream:
            for row in added:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
        if os.environ.get('CV50_MEASURE_COPIES') == '1':
            with (directory / 'copies.log').open('w') as log:
                subprocess.run([str(P.PY), str(P.TOOLS / 'lab_paper_copies.py'), school],
                               env=dict(os.environ, CS_ATLAS_CODE=str(P.CODE)), stdout=log, stderr=subprocess.STDOUT, check=True)
        result = dict(school=school, status='integrated', inserted=inserted, labs=labs, recovered=len(added),
                      admission_mode='canonical_normal_build',
                      copy_measurement='measured' if os.environ.get('CV50_MEASURE_COPIES') == '1' else 'deferred',
                      scientific_inputs=before, package_hashes={name: hashlib.sha256(P.data(name, school).read_bytes()).hexdigest() for name in PACKAGE})
    receipt.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return result


def published_checkpoint(school, directory):
    """Only a complete, published, schema-valid build may be finalized."""
    built = directory / 'current-build' / school
    checkpoint = directory / 'added-papers.jsonl.gz'
    report = built / 'report.json'
    if not checkpoint.exists() or not report.exists() or checkpoint.stat().st_mtime_ns < report.stat().st_mtime_ns:
        raise ValueError('No completed native publication checkpoint')
    for name in PACKAGE:
        file = P.data(name, school)
        if not file.exists() or file.read_bytes() != (built / name).read_bytes():
            raise ValueError('Native package is not completely published: ' + name)
    validate_package(school, built)
    return built


def finalize_published(school):
    """Resume after admission when an optional catalogue measurement was stopped."""
    import provenance
    directory = DEST / school
    receipt = directory / 'result.json'
    if receipt.exists():
        return json.loads(receipt.read_text())
    built = published_checkpoint(school, directory)
    recorded = json.loads((built / 'report.json').read_text())['provenance']
    current = provenance.block(school)
    if R.scientific_provenance(recorded, school) != R.scientific_provenance(current, school):
        raise ValueError('Native scientific inputs changed after publication')
    for name in ('dblp-recovered.jsonl.gz', 'labpage-recovered.jsonl.gz'):
        path = str(P.data(name, school))
        if (recorded['inputs'].get(path) or {}).get('sha256') != (current['inputs'].get(path) or {}).get('sha256'):
            raise ValueError('Native recovery inputs changed after publication')
    selected = qualified_inputs(school)
    old = collections.defaultdict(list); new = collections.defaultdict(list)
    for file, groups in ((directory / 'canonical-before/lab_papers.jsonl.gz', old), (built / 'lab_papers.jsonl.gz', new)):
        for row in rows(file):
            groups[row['pi']].append(row)
    labs = []; added = []
    for p in R.packets():
        if p['school'] != school:
            continue
        pi = p['pi']
        additions = R.new_paper_rows(old[pi], new[pi])
        source_keys = set().union(*(source_ids(row, kind) for kind, values in selected.items() for row in values if row['pi'] == pi))
        recovered = [row for row in additions if R.edition_ids(row) & source_keys]
        added += [dict(row, cv50_rank=p['rank']) for row in recovered]
        labs.append(dict(rank=p['rank'], school=school, pi=pi, native_before=len(old[pi]), native_after=len(new[pi]),
                         recovered_new_distinct=len(recovered), total_refresh_additions=len(additions)))
    if rows(directory / 'added-papers.jsonl.gz') != added:
        raise ValueError('Published addition checkpoint does not match the native package')
    result = dict(school=school, status='integrated', labs=labs, recovered=len(added),
                  admission_mode='canonical_normal_build', copy_measurement='deferred', resumed_after_publication=True,
                  scientific_inputs=R.scientific_provenance(current, school),
                  package_hashes={name: provenance.sha256(P.data(name, school)) for name in PACKAGE})
    receipt.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--school')
    parser.add_argument('--finalize-published', action='store_true')
    args = parser.parse_args()
    if args.school:
        (finalize_published if args.finalize_published else apply)(args.school)
        return
    from concurrent.futures import ThreadPoolExecutor
    schools = sorted({p['school'] for p in R.packets()})
    def one(school):
        result = subprocess.run([str(P.PY), str(Path(__file__).resolve()), '--school', school], check=False)
        return dict(school=school, exit_code=result.returncode)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, schools))
    (DEST / 'runs.json').write_text(json.dumps(results, indent=2) + '\n')
    if any(r['exit_code'] for r in results):
        raise RuntimeError('Canonical recovery integration failed; see per-school build.log')


if __name__ == '__main__':
    main()
