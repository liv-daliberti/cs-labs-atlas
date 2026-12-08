"""Export zero-paper PI labs from the exact immutable website input snapshot.

Run with the atlas interpreter and its tools on PYTHONPATH; pass --inputs to
the website publication's inputs directory. No research packages are modified.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path

import atlas_paths as P

OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(name, rows, fields):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def cell(text):
    return str(text or '').replace('|', '\\|').replace('\n', ' ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    args = parser.parse_args()
    inputs = args.inputs.resolve()
    manifest_path = inputs / 'MANIFEST.json'
    manifest = json.loads(manifest_path.read_text())
    selection = json.loads((OUT / 'selection.json').read_text())
    assert set(manifest['schools']) == {s['school'] for s in selection['schools']}
    ledger_path = P.hfile(inputs / 'hierarchy', 'zero-paper-labs.json')
    ledger = json.loads(ledger_path.read_text())
    diagnoses = {(r['school'], r['pi']): r for r in ledger['zero_papers']}
    captured = {}

    def checked_path(name, school=None):
        path = P.hfile(inputs / 'hierarchy', name, school)
        key = path.relative_to(inputs).as_posix()
        assert sha(path) == manifest['files'][key]['sha256'], key
        captured[key] = manifest['files'][key]
        return path

    home_rows = json.loads(checked_path('home-departments.json').read_text())
    homes = {}
    for row in home_rows:
        if row.get('status') == 'accepted' and row.get('home_department'):
            homes.setdefault((row.get('school'), row.get('name')), set()).add(row['home_department'])
    summaries, rows = [], []
    for school in selection['schools']:
        sid = school['school']
        pis_path = checked_path('pis.json', sid)
        report = json.loads(checked_path('report.json', sid).read_text())
        pis = json.loads(pis_path.read_text())
        assert len({p['pi'] for p in pis}) == len(pis), sid
        with gzip.open(checked_path('lab_papers.jsonl.gz', sid), 'rt') as handle:
            actual = Counter(json.loads(line)['pi'] for line in handle if line.strip())
        assert not set(actual) - {p['pi'] for p in pis}, sid
        assert len(pis) == report['counts']['pis'], sid
        for p in pis:
            assert actual[p['pi']] == p['counts']['labPapers'], (sid, p['pi'])
        zero = sorted((p for p in pis if actual[p['pi']] == 0), key=lambda p: p['pi'].casefold())
        assert len(pis) - len(zero) == report['counts']['pis_with_lab_papers'], sid
        summary = dict(**school, total_labs=len(pis), labs_with_papers=len(pis)-len(zero),
                       labs_without_papers=len(zero), package_built_at=report.get('builtAt', ''))
        summaries.append(summary)
        for p in zero:
            d = diagnoses[(sid, p['pi'])]
            lab, basis = p.get('lab') or {}, p.get('piBasis') or {}
            rows.append(dict(rank=school['rank'], school=sid, university=school['label'], pi=p['pi'],
                             alternate_names='; '.join(n for n in p.get('names', []) if n != p['pi']),
                             lab=lab.get('name') or p['pi'] + ' group',
                             departments='; '.join(p.get('departments') or []),
                             accepted_home_department='; '.join(sorted(homes.get((sid, p['pi']), set()))), paper_count=0,
                             diagnosis=d['diagnosis'], reviewed_verdict=d['verdict'], reviewed_reason=d.get('reason') or '',
                             lab_url=lab.get('url') or '', evidence_url=basis.get('url') or (lab.get('evidence') or {}).get('url') or '',
                             package_built_at=summary['package_built_at'], snapshot_path=str(pis_path),
                             current_package_path=str(P.data('pis.json', sid))))
    assert len(rows) == sum(s['labs_without_papers'] for s in summaries)
    assert len(rows) == len({(r['school'], r['pi']) for r in rows})
    checked_path('zero-paper-labs.json')
    assert all(sha(inputs / key) == meta['sha256'] for key, meta in captured.items())
    write_csv('labs-with-no-papers.csv', rows, list(rows[0]))
    write_csv('school-summary.csv', summaries, list(summaries[0]))
    now = datetime.now(timezone.utc).isoformat()
    lines = ['# Labs with no recorded papers — top 45 schools', '',
             f'Exported {now}. Website snapshot: `{manifest["publication"]}`.', '',
             f'**{len(rows):,} labs without recorded papers across {len(summaries)} schools; '
             f'{sum(s["total_labs"] for s in summaries):,} PI labs checked.**', '',
             'School selection and order follow the first 45 rows of the pasted table. Counts use the exact '
             'new website input snapshot, rather than the table’s older individual measurements. '
             'Zero means no qualifying papers recorded in this dataset, not proof that the lab has never published. '
             'Reviewed explanations and unresolved cases are both included. Counts include the source-reviewed easy-case recovery batch.', '',
             '[Download all labs as CSV](labs-with-no-papers.csv) · [School summary CSV](school-summary.csv)', '',
             '| Rank | School | PI labs checked | Without papers |', '| --- | --- | ---: | ---: |']
    lines += [f'| {s["rank"]} | {cell(s["label"])} | {s["total_labs"]} | {s["labs_without_papers"]} |' for s in summaries]
    for school in summaries:
        lines += ['', f'## {school["rank"]}. {school["label"]} — {school["labs_without_papers"]} labs', '',
                  f'Package built at: {school["package_built_at"]}.', '']
        local = [r for r in rows if r['school'] == school['school']]
        if not local:
            lines.append('Every recorded PI lab has at least one qualifying paper.')
            continue
        lines += ['| PI | Department(s) | Diagnosis | Review | Profile / lab |', '| --- | --- | --- | --- | --- |']
        for r in local:
            url = r['lab_url'].replace(' ', '%20').replace('(', '%28').replace(')', '%29')
            link = f'[Source]({url})' if url.startswith(('http://', 'https://')) else ''
            lines.append('| ' + ' | '.join([cell(r['pi']), cell(r['accepted_home_department'] or r['departments']), cell(r['diagnosis']),
                                           cell(r['reviewed_verdict']), link]) + ' |')
    (OUT / 'labs-by-school.md').write_text('\n'.join(lines) + '\n')
    result = dict(exported_at_utc=now, publication=manifest['publication'], schools=len(summaries),
                  total_pi_labs=sum(s['total_labs'] for s in summaries), labs_without_papers=len(rows),
                  schools_without_gaps=sum(s['labs_without_papers'] == 0 for s in summaries),
                  selection_sha256=sha(OUT / 'selection.json'), input_manifest=str(manifest_path),
                  input_manifest_sha256=sha(manifest_path), inputs=captured,
                  validation='Every PI paper count checked against actual lab_papers.jsonl.gz records and report totals; all inputs checksum-verified.',
                  files={name: sha(OUT / name) for name in ['labs-with-no-papers.csv', 'school-summary.csv', 'labs-by-school.md']})
    (OUT / 'snapshot-manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('inputs', 'files')}, indent=2))


if __name__ == '__main__':
    main()
