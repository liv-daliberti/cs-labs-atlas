"""Export the current school scientific records, grouped by lab, with provenance."""
import collections
import csv
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

import atlas_paths as P


def main():
    school = sys.argv[1]
    label = {'nus': 'NUS', 'uci': 'UC Irvine'}[school]
    out = Path(__file__).resolve().parent / school
    out.mkdir(exist_ok=True)
    sources = {name: P.data(name, school) for name in ('pis.json', 'lab_papers.jsonl.gz')}
    pis = json.loads(sources['pis.json'].read_text())
    with gzip.open(sources['lab_papers.jsonl.gz'], 'rt') as stream:
        papers = [json.loads(line) for line in stream]
    labs = {p['pi']: p for p in pis}
    assert len(labs) == len(pis), 'Duplicate PI names'
    assert all(p['pi'] in labs for p in papers), 'Paper names an unknown PI'
    groups = collections.defaultdict(list)
    for paper in papers:
        groups[paper['pi']].append(paper)
    slugs = {}
    for pi in pis:
        name = pi['pi']
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
        assert slug not in slugs.values(), 'Duplicate lab filename'
        slugs[name] = slug
    lab_dir = out / 'labs'
    lab_dir.mkdir(exist_ok=True)
    fields = ['pi', 'title', 'year', 'date', 'doi', 'openalex', 'venue', 'landing', 'identity', 'appointment', 'pi_affiliations', 'editions']
    with (out / 'papers-by-lab.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for name in sorted(labs, key=str.casefold):
            for paper in sorted(groups[name], key=lambda x: (-(x.get('year') or 0), x['title'])):
                writer.writerow(dict(pi=name, title=paper['title'], year=paper.get('year'), date=paper.get('date'),
                                     doi=paper.get('doi'), openalex=paper.get('oa'), venue=paper.get('venue'),
                                     landing=paper.get('landing'), identity=paper.get('identity'),
                                     appointment=json.dumps(paper.get('appointment'), ensure_ascii=False),
                                     editions=json.dumps(paper.get('editions') or [], ensure_ascii=False),
                                     pi_affiliations=json.dumps((paper.get('authorship') or {}).get('raw_affiliations') or [], ensure_ascii=False)))
    index = [f'# {label} paper inventory by lab', '',
             'Current build, 2016–2026. These are attributed records, pending later identity and paper audits; this inventory is not a completeness certification.', '',
             f'{len(pis):,} labs; {len(papers):,} lab–paper links; {len({p["oa"] for p in papers}):,} distinct OpenAlex works. Coauthored papers can appear under several labs.', '',
             '[All papers and attribution evidence (CSV)](papers-by-lab.csv)', '',
             '| PI / lab | Papers | Years in current papers |', '|---|---:|---|']
    for name in sorted(labs, key=str.casefold):
        rows = sorted(groups[name], key=lambda x: (-(x.get('year') or 0), x['title']))
        years = sorted({p['year'] for p in rows})
        year_label = f'{min(years)}–{max(years)}' if years else '—'
        index.append(f'| [{name}](labs/{slugs[name]}.md) | {len(rows)} | {year_label} |')
        lines = [f'# {name}', '', f'{len(rows):,} attributed papers in the current {label} build.', '',
                 'Attribution is provisional until the later identity and paper audits pass. See the CSV for appointment and identity evidence.', '']
        if not rows:
            lines += ['No papers attributed in this build. This is an unresolved coverage gap, not proof of no publications.', '']
        for paper in rows:
            title = paper['title'].replace('[', r'\[').replace(']', r'\]').replace('\n', ' ')
            url = paper.get('landing') or paper.get('oa')
            lines.append(f'- {paper.get("year", "—")}: [{title}]({url}) — {paper.get("venue") or "venue unavailable"}')
        (lab_dir / f'{slugs[name]}.md').write_text('\n'.join(lines) + '\n')
    (out / 'papers-by-lab.md').write_text('\n'.join(index) + '\n')
    manifest = dict(school=school, labs=len(pis), lab_paper_links=len(papers), unique_works=len({p['oa'] for p in papers}),
                    labs_with_papers=sum(bool(groups[name]) for name in labs), labs_without_papers=[name for name in labs if not groups[name]],
                    sources={name: dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for name, path in sources.items()})
    (out / 'inventory-manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'sources'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
