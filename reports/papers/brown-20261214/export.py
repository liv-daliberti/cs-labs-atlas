"""Export the exact native Brown paper set and an index covering every PI."""
import collections
import csv
import gzip
import hashlib
import json
import os
import re
from pathlib import Path

import atlas_paths as P

out = Path(os.environ['BROWN_REPORT'])
dest = Path(os.environ.get('BROWN_EXPORT', str(out / 'bibliography')))
dest.mkdir(parents=True, exist_ok=True)
(dest / 'labs').mkdir(exist_ok=True)
pis = json.loads(P.data('pis.json', 'brown').read_text())
with gzip.open(P.data('lab_papers.jsonl.gz', 'brown'), 'rt') as stream:
    papers = [json.loads(line) for line in stream]
groups = collections.defaultdict(list)
works = collections.defaultdict(list)
for row in papers:
    groups[row['pi']].append(row)
    works[row['oa']].append(row)
labs_with_papers = sum(bool(groups.get(pi['pi'])) for pi in pis)
fields = ['pi', 'title', 'year', 'date', 'doi', 'openalex', 'venue', 'landing', 'identity', 'appointment', 'pi_affiliations']
with (dest / 'papers.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    for row in sorted(papers, key=lambda r: (r['pi'], -(r.get('year') or 0), r['title'])):
        writer.writerow(dict(pi=row['pi'], title=row['title'], year=row.get('year'), date=row.get('date'),
                             doi=row.get('doi'), openalex=row['oa'], venue=row.get('venue'), landing=row.get('landing'),
                             identity=row.get('identity'), appointment=json.dumps(row.get('appointment'), ensure_ascii=False),
                             pi_affiliations=json.dumps((row.get('authorship') or {}).get('raw_affiliations') or [], ensure_ascii=False)))
with (dest / 'distinct-papers.csv').open('w', newline='') as stream:
    writer = csv.writer(stream)
    writer.writerow(['openalex', 'doi', 'title', 'year', 'pis'])
    for wid, rows in sorted(works.items()):
        row = rows[0]
        writer.writerow([wid, row.get('doi'), row['title'], row.get('year'), '; '.join(sorted({r['pi'] for r in rows}))])
index = ['# Brown University — all PI labs and attributed papers', '',
         'The exact native 2016–2026 paper inventory. Later paper and accuracy audits remain separate; this is not a claim of absolute bibliography completeness.', '',
         f'{len(pis)} PIs; {len(papers):,} PI–paper links; {len(works):,} distinct OpenAlex work IDs; {labs_with_papers} labs with papers.', '',
         '[All papers and attribution evidence](papers.csv) · [Distinct papers and their PIs](distinct-papers.csv)', '',
         '| PI | Papers | Years |', '|---|---:|---|']
slugs = set()
for pi in sorted(pis, key=lambda p: p['pi'].casefold()):
    name = pi['pi']
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    assert slug not in slugs
    slugs.add(slug)
    rows = sorted(groups[name], key=lambda r: (-(r.get('year') or 0), r['title']))
    years = sorted({r['year'] for r in rows})
    span = f'{min(years)}–{max(years)}' if years else '—'
    index.append(f'| [{name}](labs/{slug}.md) | {len(rows)} | {span} |')
    lines = [f'# {name}', '', f'{len(rows):,} attributed papers in the current Brown native build.', '',
             'Paper and accuracy audits remain open. See the CSV for identity, affiliation and appointment evidence.', '']
    if not rows:
        lines += ['No attributed in-window paper found by the inspected sources. This is a research gap, not proof of no publications.', '']
    for row in rows:
        title = row['title'].replace('[', r'\[').replace(']', r'\]').replace('\n', ' ')
        lines.append(f'- {row.get("year", "—")}: [{title}]({row.get("landing") or row["oa"]}) — {row.get("venue") or "venue unavailable"}')
    (dest / 'labs' / f'{slug}.md').write_text('\n'.join(lines) + '\n')
(dest / 'all-labs.md').write_text('\n'.join(index) + '\n')
manifest = dict(labs=len(pis), labs_with_papers=labs_with_papers, lab_paper_links=len(papers), distinct_works=len(works),
                inputs={name: dict(path=str(P.data(name, 'brown')), sha256=hashlib.sha256(P.data(name, 'brown').read_bytes()).hexdigest())
                        for name in ['pis.json', 'lab_papers.jsonl.gz']})
(dest / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest), flush=True)
