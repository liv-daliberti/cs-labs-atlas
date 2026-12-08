"""Refresh NTU's paper measurements only; retain every other observation."""
import copy
import csv
import datetime as dt
import gzip
import json

import atlas_paths as P

B = P.SCRATCH / 'ntu-target40-20261208'
WT = P.ROOT / 'worktrees/ntu-target40-1208'
FOLDER = WT / 'reports/schools/easy-wins-20261126'
proof = json.loads((B / 'integration-validation.json').read_text())
assert proof['canonical']['after_empty'] == 39 and proof['public']['after_empty'] == 40
pis = json.loads((B / 'canonical-five/pis.json').read_text())
with gzip.open(B / 'canonical-five/lab_papers.jsonl.gz', 'rt') as handle:
    rows = [json.loads(line) for line in handle]
covered = sum(bool(pi['counts']['labPapers']) for pi in pis)
assert covered == 401 and len(pis) == 440
percent = 100 * covered / len(pis)
stamp = dt.datetime.now(dt.timezone.utc).isoformat()
for name in ['snapshot.json', 'snapshot-ranked.json']:
    path = FOLDER / name
    doc = json.loads(path.read_text())
    others = copy.deepcopy([r for r in doc['rows'] if r['school'] != 'ntu'])
    row = next(r for r in doc['rows'] if r['school'] == 'ntu')
    before = row['paper_percent']
    row.update(pis_with_papers=covered, paper_percent=percent, pi_paper_rows=len(rows),
               unique_papers=len({r.get('work') or r['oa'] for r in rows}),
               paper_only_refresh=dict(measured_at_utc=stamp, code_commit=proof['native']['code_commit'],
                                       outputs=proof['canonical']['outputs'], research_empty=39, public_empty=40,
                                       scope='Only paper coverage/counts remeasured. Existing student, copy, home, gate and audit measurements retain their earlier timestamps. Public excludes Ding pending source year.'))
    for field in ['pis.json', 'report.json', 'lab_papers.jsonl.gz']:
        source = B / 'canonical-five' / field
        row['sources'][field] = str(source)
        row['source_signatures'][field] = [source.stat().st_mtime_ns, source.stat().st_size]
    if 'score_components' in row:
        row['score_components']['papers'] = percent / 100
        row['completion_score'] += 20 * (percent - before) / 100
        if row.get('completion_score_max') is not None:
            row['completion_score_max'] += 20 * (percent - before) / 100
    assert others == [r for r in doc['rows'] if r['school'] != 'ntu']
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
table = FOLDER / 'table.md'
text = table.read_text()
lines = [line for line in text.splitlines() if '| NTU |' in line]
assert len(lines) == 1
line = lines[0]
fields = line.split('|')
assert fields[2].strip() == 'NTU'
fields[3] = f' {next(r for r in json.loads((FOLDER / "snapshot-ranked.json").read_text())["rows"] if r["school"] == "ntu")["completion_score"]:.1f} '
fields[6] = f' {percent:.1f}% '
text = text.replace(line, '|'.join(fields))
note = (f'NTU paper-only refresh {stamp}: research coverage is 401/440 (39 empty); '
        'the bounded public update covers 400/440 (40 empty), holding Ding for unproven publication year. '
        'Other NTU measurements and all other schools retain their recorded snapshots.\n\n')
text = text.replace('# All-school progress refresh\n\n', '# All-school progress refresh\n\n' + note, 1)
table.write_text(text)
plain = FOLDER / 'table.txt'
lines = [item for item in plain.read_text().splitlines() if '| NTU |' in item]
assert len(lines) == 1
plain.write_text(plain.read_text().replace(lines[0], '|'.join(fields)))
csv_path = FOLDER / 'table.csv'
with csv_path.open(newline='') as handle:
    reader = csv.DictReader(handle)
    columns, records = reader.fieldnames, list(reader)
others = copy.deepcopy([record for record in records if record['School'] != 'NTU'])
record = next(record for record in records if record['School'] == 'NTU')
record['Score'] = fields[3].strip()
record['PIs w/ papers'] = f'{percent:.1f}%'
assert others == [record for record in records if record['School'] != 'NTU']
with csv_path.open('w', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
validation_path = FOLDER / 'validation.json'
validation = json.loads(validation_path.read_text())
validation['ntu_paper_only_refresh'] = dict(research_covered=401, public_covered=400, paper_measurement_at_utc=stamp,
                                          other_metrics_retained=True, other_school_rows_preserved=True)
validation_path.write_text(json.dumps(validation, ensure_ascii=False, indent=2) + '\n')
print('NTU paper-only progress updated; all other school observations preserved.', flush=True)
