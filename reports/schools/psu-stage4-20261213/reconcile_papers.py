"""Account for every original PSU lab-paper ID in the private native rebuild."""
import gzip
import hashlib
import json
from pathlib import Path

import atlas_paths as P


def read(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


def main():
    report = Path(__file__).resolve().parent
    manifest = json.loads((report / 'baseline-inventory-manifest.json').read_text())
    baseline_path = Path(manifest['sources']['lab_papers.jsonl.gz']['path'])
    expected = manifest['sources']['lab_papers.jsonl.gz']['sha256']
    if hashlib.sha256(baseline_path.read_bytes()).hexdigest() != expected:
        bundle = json.loads((report / 'baseline-bundle-receipt.json').read_text())
        baseline_path = Path(bundle['lab_papers.jsonl.gz']['backup_path'])
    assert hashlib.sha256(baseline_path.read_bytes()).hexdigest() == expected, 'Original baseline bytes changed'
    native_path = P.data('lab_papers.jsonl.gz', 'psu')
    assert native_path != baseline_path, 'Baseline and native output must be distinct'
    before, after = read(baseline_path), read(native_path)
    old = {(p['pi'], p['oa']): p for p in before}
    new = {(p['pi'], p['oa']): p for p in after}
    editions = {(p['pi'], e['oa']): p for p in after for e in p.get('editions') or [] if e.get('oa')}
    remapped, lost = [], []
    for key in sorted(old.keys() - new.keys()):
        if key in editions:
            p, q = old[key], editions[key]
            remapped.append(dict(pi=key[0], original=key[1], retained_as_edition_of=q['oa'], original_title=p['title'], selected_title=q['title']))
        else:
            lost.append(dict(pi=key[0], oa=key[1], title=old[key]['title']))
    result = dict(school='psu', native_private=P.overlay_main() is not None, baseline_path=str(baseline_path), baseline_sha256=manifest['sources']['lab_papers.jsonl.gz']['sha256'],
                  native_path=str(native_path), native_sha256=hashlib.sha256(native_path.read_bytes()).hexdigest(),
                  before=dict(labs=len({p['pi'] for p in before}), lab_paper_links=len(before), unique_works=len({p['oa'] for p in before})),
                  after=dict(labs=len({p['pi'] for p in after}), lab_paper_links=len(after), unique_works=len({p['oa'] for p in after})),
                  added_links=len(new.keys()-old.keys()), retained_original_ids=len(old.keys() & new.keys()),
                  remapped_editions=remapped, lost_original_records=lost,
                  original_records_conserved=not lost)
    (report / 'paper-conservation.json').write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in {'remapped_editions','lost_original_records'}},indent=2))
    assert not lost, 'Source changes require individual scientific review of lost records'


if __name__ == '__main__':
    main()
