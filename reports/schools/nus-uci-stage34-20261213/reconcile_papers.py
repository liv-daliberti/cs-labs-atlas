"""Account for every original lab-paper ID, including editions, after the native rebuild."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import atlas_paths as P


def read(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


def main(school):
    report = Path(__file__).resolve().parent / school
    receipt = json.loads((report / 'baseline-bundle-receipt.json').read_text())
    baseline = receipt['lab_papers.jsonl.gz']
    before_path = Path(baseline['backup_path'])
    assert hashlib.sha256(before_path.read_bytes()).hexdigest() == baseline['sha256']
    after_path = P.data('lab_papers.jsonl.gz', school)
    before, after = read(before_path), read(after_path)
    old = {(p['pi'], p['oa']): p for p in before}
    new = {(p['pi'], p['oa']): p for p in after}
    editions = {(p['pi'], e['oa']): p for p in after for e in p.get('editions') or [] if e.get('oa')}
    remapped, lost = [], []
    for key in sorted(old.keys() - new.keys()):
        if key in editions:
            remapped.append(dict(pi=key[0], original=key[1], retained_as_edition_of=editions[key]['oa']))
        else:
            lost.append(dict(pi=key[0], oa=key[1], title=old[key]['title']))
    old_labs = {p['pi'] for p in json.loads(Path(receipt['pis.json']['backup_path']).read_text())}
    new_labs = {p['pi'] for p in json.loads(P.data('pis.json', school).read_text())}
    result = dict(school=school, baseline_sha256=baseline['sha256'], native_sha256=hashlib.sha256(after_path.read_bytes()).hexdigest(),
                  before=dict(labs=len(old_labs), lab_paper_links=len(before), unique_works=len({p['oa'] for p in before})),
                  after=dict(labs=len(new_labs), lab_paper_links=len(after), unique_works=len({p['oa'] for p in after})),
                  added_links=len(new.keys()-old.keys()), retained_original_ids=len(old.keys() & new.keys()),
                  remapped_editions=remapped, lost_original_records=lost, lost_labs=sorted(old_labs-new_labs),
                  original_records_conserved=not lost and old_labs <= new_labs)
    (report / 'paper-conservation.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in {'remapped_editions', 'lost_original_records'}}, ensure_ascii=False))
    assert result['original_records_conserved'], 'Review each lost scientific record before proceeding'


if __name__ == '__main__':
    main(sys.argv[1])
