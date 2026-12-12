"""Record complete Michigan native differences without granting acceptance.

Whole rows and their multiplicities are retained. Every changed PI field and
every changed paper, edition, member and link is exposed, across the whole
school. This diagnostic never waives a difference or installs school data.
"""
import argparse
import collections
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import subprocess


NAMES = ('pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz',
         'census-faculty.json')


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    path = Path(path)
    if path.name.endswith('.jsonl.gz'):
        with gzip.open(path, 'rt', encoding='utf-8') as stream:
            return [json.loads(line) for line in stream if line.strip()]
    return json.loads(path.read_text())


def counted(rows):
    return collections.Counter(encoded(row) for row in rows)


def delta(old, new):
    before, after = counted(old), counted(new)
    return dict(before=sum(before.values()), after=sum(after.values()),
                removed=[dict(record=json.loads(row), multiplicity=n) for row, n in sorted((before - after).items())],
                added=[dict(record=json.loads(row), multiplicity=n) for row, n in sorted((after - before).items())])


def pi_delta(old, new):
    before, after = {p['pi']: p for p in old}, {p['pi']: p for p in new}
    assert len(before) == len(old) and len(after) == len(new), 'Duplicate native PI keys'
    changed = {}
    for person in sorted(before.keys() & after.keys()):
        a, b = before[person], after[person]
        fields = {}
        for field in sorted(a.keys() | b.keys()):
            if (field in a, a.get(field)) != (field in b, b.get(field)):
                fields[field] = dict(before_present=field in a, after_present=field in b,
                                     before=a.get(field), after=b.get(field))
        if fields:
            changed[person] = fields
    return dict(removed={p: before[p] for p in sorted(before.keys() - after.keys())},
                added={p: after[p] for p in sorted(after.keys() - before.keys())}, changed=changed)


def flattened_students(document):
    return [dict(pi=pi, row=row) for pi, rows in document.items() for row in rows]


def compare(old, new, allowed):
    pi = pi_delta(old['pis.json'], new['pis.json'])
    students = delta(flattened_students(old['students.json']), flattened_students(new['students.json']))
    papers = delta(old['lab_papers.jsonl.gz'], new['lab_papers.jsonl.gz'])
    links = delta(old['student_papers.jsonl.gz'], new['student_papers.jsonl.gz'])
    census = delta(old['census-faculty.json'], new['census-faculty.json'])
    affected = sorted({row['record']['pi'] for side in ('removed', 'added') for row in papers[side]})
    return dict(pi_fields=pi, complete_student_rows=students, complete_paper_rows=papers,
                complete_student_link_rows=links, complete_census_rows=census,
                all_paper_change_people=affected,
                paper_change_people_outside_repair=sorted(set(affected) - set(allowed)),
                student_rows_preserved_with_multiplicity=not students['removed'],
                student_links_preserved_with_multiplicity=not links['removed'],
                entire_old_paper_rows_preserved_with_multiplicity=not papers['removed'],
                no_prior_pi_removed=not pi['removed'])


def main(args):
    candidate = args.candidate.resolve()
    assert not args.output.exists(), 'Keep previous diagnostics immutable'
    bindings = {name: sha(candidate / name) for name in (
        'input-seal.json', 'output-receipt.json', 'native-output-manifest.json', 'repair-board.json')}
    seal = read(candidate / 'input-seal.json')
    native = read(candidate / 'output-receipt.json')
    manifest = read(candidate / 'native-output-manifest.json')
    board = read(candidate / 'repair-board.json')
    assert bindings['repair-board.json'] == seal['repair_board_sha256']
    assert seal['school'] == native['school'] == board['school'] == 'michigan'
    assert seal['code_commit'] == native['code_commit']
    assert native['canonical_unchanged'] and manifest == native['complete_native_outputs']
    job = candidate.name.removeprefix('native-')
    assert candidate.name == 'native-' + job and job.isdigit()
    raw = subprocess.check_output(['sacct', '-n', '-P', '-j', job,
                                   '--format=JobIDRaw,State,ExitCode'], text=True)
    rows = [line.split('|')[:3] for line in raw.splitlines() if line.split('|')[0] == job]
    assert rows == [[job, 'COMPLETED', '0:0']], rows
    allowed = board['allowed_changed_people']
    assert len(allowed) == len(set(allowed)) == 84
    identity_people = list(allowed)
    role_people = [c['person'] for c in (board.get('supplemental_role_repairs') or {}).get('cases', [])]
    allowed = sorted(set(allowed) | set(role_people))
    overlay = Path(seal['overlay']).resolve()
    assert candidate in overlay.parents
    refs, old, new = {}, {}, {}
    for name in NAMES:
        a, b = candidate / 'admitted' / name, Path(manifest[name]['path'])
        assert overlay in b.resolve().parents
        a_sha, b_sha = sha(a), sha(b)
        assert a_sha == seal['canonical_output_preimages'][name]['fingerprint']['sha256'], name
        assert b_sha == manifest[name]['fingerprint']['sha256'], name
        refs[name] = dict(before=dict(path=str(a), sha256=a_sha), after=dict(path=str(b), sha256=b_sha))
        old[name], new[name] = read(a), read(b)
    # Census is a document containing rows rather than a bare list.
    for document in (old, new):
        census = document['census-faculty.json']
        if isinstance(census, dict):
            assert isinstance(census.get('faculty'), list), 'Unknown census shape'
            document['census-faculty.json'] = census['faculty']
    result = compare(old, new, allowed)
    for ref in refs.values():
        for item in ref.values():
            assert sha(item['path']) == item['sha256'], 'Input changed during comparison'
    assert all(sha(candidate / name) == h for name, h in bindings.items()), 'Producer receipt changed during comparison'
    result.update(school='michigan', candidate=str(candidate), native_producer_commit=seal['code_commit'],
                  native_job=dict(job=job, state='COMPLETED', exit_code='0:0'),
                  source_files=refs, input_seal_sha256=bindings['input-seal.json'],
                  output_receipt_sha256=bindings['output-receipt.json'],
                  native_output_manifest_sha256=bindings['native-output-manifest.json'],
                  repair_board_sha256=bindings['repair-board.json'],
                  checker_sha256=sha(__file__), recorded_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  identity_source_people=identity_people, role_source_people=role_people,
                  diagnostic_only=True, promotion_approved=False,
                  limits='Every difference requires inspection. This diagnostic grants no source, identity, calendar, affiliation or conservation exception.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(encoded(dict(output=str(args.output), sha256=sha(args.output),
                       changed_pi_count=len(result['pi_fields']['changed']),
                       paper_change_people_outside_repair=result['paper_change_people_outside_repair'],
                       removed_student_rows=len(result['complete_student_rows']['removed']),
                       removed_complete_paper_rows=len(result['complete_paper_rows']['removed']))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    main(parser.parse_args())
