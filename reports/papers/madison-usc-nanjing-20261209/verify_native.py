"""Require coherent package components and conserve every prior lab-paper claim."""
import argparse
import collections
import gzip
import hashlib
import json
import shutil

import atlas_paths as P
from pi_hierarchy import ndoi


def papers(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def identifiers(paper):
    result = set()
    for row in [paper, *(paper.get('editions') or [])]:
        for name in ('work', 'oa'):
            if row.get(name):
                result.add((name, row[name]))
        if row.get('doi'):
            result.add(('doi', ndoi(row['doi'])))
    return result


def coherence(pis, rows, report):
    index = {pi['pi']: pi for pi in pis}
    assert len(index) == len(pis), 'Duplicate native lab labels'
    counts = collections.Counter(row['pi'] for row in rows)
    assert set(counts) <= set(index), 'A paper names a lab absent from the native PI package'
    for name, pi in index.items():
        assert pi['counts']['labPapers'] == counts[name], f'Native lab/paper counter mismatch: {name}'
    expected = dict(pis=len(pis), lab_papers=len(rows), pis_with_lab_papers=sum(bool(counts[pi['pi']]) for pi in pis))
    for name, value in expected.items():
        assert report['counts'][name] == value, f'Native report counter mismatch: {name}'
    return expected


def verify(school, *, canonical=False):
    root = P.SCRATCH / 'madison-usc-nanjing-20261209'
    if not canonical:
        assert P.CODE.resolve() == (root / f'private-{school}').resolve()
    products = {name: P.data(name, school) for name in ('pis.json', 'report.json', 'lab_papers.jsonl.gz', 'students.json', 'student_papers.jsonl.gz')}
    pi_rows = json.loads(products['pis.json'].read_text())
    rows = papers(products['lab_papers.jsonl.gz'])
    report = json.loads(products['report.json'].read_text())
    current = coherence(pi_rows, rows, report)
    old_pis = json.loads((root / 'baseline' / school / 'pis.json').read_text())
    baseline = papers(root / 'baseline' / school / 'lab_papers.jsonl.gz')
    index = {pi['pi']: pi for pi in pi_rows}
    assert set(index) == {pi['pi'] for pi in old_pis}, 'A current admitted lab was removed or renamed during reconciliation'
    prior_fact_losses = []
    for old in old_pis:
        new = index[old['pi']]
        for field in ('rank', 'title', 'departments', 'piBasis'):
            if new.get(field) != old.get(field):
                prior_fact_losses.append(dict(pi=old['pi'], field=field, before=old.get(field), after=new.get(field)))
        for field in ('personIds', 'names', 'dblp', 'reviewedOpenAlex', 'orcid', 'notOpenAlex', 'mixedOpenAlex'):
            if not set(old.get(field) or []) <= set(new.get(field) or []):
                prior_fact_losses.append(dict(pi=old['pi'], field=field, lost=sorted(set(old.get(field) or []) - set(new.get(field) or []))))
        for field in ('notPapers', 'blockedClusters'):
            if old.get(field) != new.get(field):
                prior_fact_losses.append(dict(pi=old['pi'], field=field, before=old.get(field), after=new.get(field)))
        observations = {json.dumps(row, sort_keys=True) for row in (new.get('listings') or []) + (new.get('listingsAfterMove') or [])}
        for row in (old.get('listings') or []) + (old.get('listingsAfterMove') or []):
            if json.dumps(row, sort_keys=True) not in observations:
                prior_fact_losses.append(dict(pi=old['pi'], field='dated_listing', lost=row))
    aliases = collections.defaultdict(set)
    for pi in old_pis:
        for name in pi['names'] + [pi['pi']]:
            aliases[name].add(pi['pi'])
    credited = collections.defaultdict(set)
    for row in rows:
        credited[row['pi']].update(identifiers(row))
    missing, migrations = [], collections.Counter()
    for old in baseline:
        target = old['pi'] if old['pi'] in index else next(iter(aliases[old['pi']])) if len(aliases[old['pi']]) == 1 else None
        if target != old['pi']:
            migrations[(old['pi'], target)] += 1
        if not target or not (identifiers(old) & credited[target]):
            missing.append(dict(pi=old['pi'], target=target, title=old.get('title'), year=old.get('year'), identifiers=sorted(identifiers(old))))
    prefix = 'canonical-' if canonical else ''
    validation = json.loads((root / f'{prefix}{school}-native-validation.json').read_text())
    assert validation['files_checked'] >= 6, 'Required native schema coverage is incomplete'
    result = dict(school=school, status='pass' if not prior_fact_losses and not missing and validation['violations']==0 else 'hold',
        interpretation='Exact coupled native counts and preservation, not a certificate that every real-world publication is indexed',
        current=current, labs_without_papers=current['pis']-current['pis_with_lab_papers'], original_paper_links=len(baseline),
        original_links_retained=len(baseline)-len(missing), unexplained_paper_losses=missing, prior_fact_losses=prior_fact_losses,
        retained_alias_key_migrations=[dict(source=a,target=b,links=n,basis='Unique alias already present in the frozen current native lab before this work') for (a,b),n in migrations.items()],
        schema=dict(files_checked=validation['files_checked'], violations=validation['violations']),
        producer_code=(report.get('provenance') or {}).get('code',{}).get('commit'))
    out = root / f'{prefix}{school}-native-verification.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('prior_fact_losses','unexplained_paper_losses')}))
    assert result['status']=='pass', 'Inspect retained preservation failures before sealing or delivery'
    frame = root / ('verified-canonical' if canonical else 'verified-native') / school
    frame.mkdir(parents=True, exist_ok=False)
    files = []
    for name,path in products.items():
        target = frame / name
        shutil.copy2(path,target)
        files.append(dict(name=name, source=str(path), frozen=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
    for name in ('census-faculty.json','collection.json.gz','census-overrides-school.json','identity-bindings-school.json','dblp-dump-persons-school.json.gz','dblp-dump-pages-school.json.gz'):
        path=P.data(name,school)
        if path.exists():
            target=frame/name;shutil.copy2(path,target)
            files.append(dict(name=name,source=str(path),frozen=str(target),sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
    (frame/'MANIFEST.json').write_text(json.dumps(dict(school=school,producer_code=result['producer_code'],verification_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),files=files),indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('school',choices=('uwmadison','usc'))
    verify(parser.parse_args().school)
