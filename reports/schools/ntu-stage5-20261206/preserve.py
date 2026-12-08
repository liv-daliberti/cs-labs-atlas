"""Compare exact NTU PI, membership, lab-paper and student-paper relationships."""
import gzip
import json
from pathlib import Path
import sys
import atlas_paths as P
import overlay_root as O


def load(path):
    if path.suffix == '.gz':
        with gzip.open(path, 'rt') as stream:
            return [json.loads(line) for line in stream if line.strip()]
    return json.loads(path.read_text())


def work_id(row):
    return row.get('oa') or row.get('work') or row.get('doi') or row.get('title')


def sets(paths):
    pis = load(paths['pis.json'])
    students = load(paths['students.json'])
    papers = load(paths['lab_papers.jsonl.gz'])
    links = load(paths['student_papers.jsonl.gz'])
    return {
        'pis': {p['pi'] for p in pis},
        'memberships': {(pi, json.dumps(s, sort_keys=True, ensure_ascii=False)) for pi, rows in students.items() for s in rows},
        'lab_paper_relationships': {(p['pi'], work_id(p)) for p in papers},
        'unique_papers': {work_id(p) for p in papers},
        'student_paper_relationships': {(p['pi'], p.get('student'), work_id(p), p.get('status'), p.get('basis')) for p in links},
        'paper_labs': {p['pi'] for p in papers},
        'student_labs': {p['pi'] for p in pis if p.get('counts', {}).get('students', 0)},
    }


def compare(directory):
    directory = Path(directory)
    seal = json.loads((directory / 'input-seal.json').read_text())
    names = ['pis.json', 'students.json', 'lab_papers.jsonl.gz', 'student_papers.jsonl.gz']
    before = sets({n: Path(seal['baseline'][n]) for n in names})
    derived = O.out_part(Path(seal['overlay']), 'ntu', 'derived', layout=O.layout_of())
    after = sets({n: derived / n for n in names})
    report = {k: dict(before=len(before[k]), after=len(after[k]), added=sorted(after[k] - before[k]), removed=sorted(before[k] - after[k])) for k in before}
    before_rows = load(Path(seal['baseline']['lab_papers.jsonl.gz']))
    after_rows = load(derived / 'lab_papers.jsonl.gz')
    new_aliases = {}
    old_aliases = {}
    for rows, aliases in [(before_rows, old_aliases), (after_rows, new_aliases)]:
        for row in rows:
            ids = {work_id(row)} | {work_id(e) for e in row.get('editions', [])}
            ids.discard(None)
            for identifier in ids:
                aliases[(row['pi'], identifier)] = ids
    missing_primary = before['lab_paper_relationships'] - after['lab_paper_relationships']
    kept_editions = {pair for pair in missing_primary if pair in new_aliases}
    actual_missing = missing_primary - kept_editions
    report['edition_preservation'] = dict(retained_as_editions=sorted(kept_editions), unresolved_lab_paper_relationships=sorted(actual_missing))
    # Student-paper links can likewise migrate to the native preferred edition.
    links = after['student_paper_relationships']
    expanded_links = {(pi, student, alias, status, basis) for pi, student, identifier, status, basis in links
                      for alias in new_aliases.get((pi, identifier), {identifier})}
    missing_links = before['student_paper_relationships'] - links
    kept_links = missing_links & expanded_links
    report['edition_preservation']['student_links_retained_via_editions'] = sorted(kept_links)
    report['edition_preservation']['unresolved_student_paper_relationships'] = sorted(missing_links - kept_links)
    report['all_prior_relationships_preserved'] = not (report['pis']['removed'] or report['memberships']['removed'] or actual_missing or missing_links - kept_links)
    (directory / 'preservation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: {x: len(v[x]) if isinstance(v[x], list) else v[x] for x in v} if isinstance(v, dict) else v for k, v in report.items()}, indent=2))
    return report


if __name__ == '__main__':
    compare(Path(sys.argv[1]) if len(sys.argv) > 1 else P.SCRATCH / 'stage5-ntu-20261206/baseline-native')
