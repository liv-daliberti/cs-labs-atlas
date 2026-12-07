"""Hold explicit foreign-campus claims and unresolved domestic appointments per work."""
import csv
import hashlib
import json
import os
from pathlib import Path

import atlas_paths as P

OUT = Path(os.environ['STONYBROOK_REPORT'])


def main():
    histories = {r['pi']: r for r in map(json.loads, (OUT / 'history-results.jsonl').read_text().splitlines())}
    decisions = []
    for pi, needle in [('Jihoon Ryoo', 'sites.google.com/site/jihoonryoo'), ('YoungMin Kwon', 'sites.google.com/site/youngminkwon')]:
        page = next(p for p in histories[pi]['pages'] if needle in p['url'] and p.get('status') == 200)
        quote = page['text'][:550]
        works = sorted({r['openalex'] for r in csv.DictReader((OUT / 'papers.csv').open()) if r['pi'] == pi and r['openalex']})
        for work in works:
            decisions.append(dict(id='stonybrook-domestic-' + hashlib.sha256((pi + work).encode()).hexdigest()[:16],
                                  pi=pi, match=dict(oa=work), decision='hold', reviewed_by='codex-stonybrook-papers-20261207', reviewed_at='2026-12-07',
                                  why='Owned faculty page places the current primary role at SUNY Korea; a domestic Stony Brook faculty appointment has not been established. Accepted census person retained, identity not rejected as a namesake. Hold this new paper claim pending domestic-scope evidence under D-0099.',
                                  evidence=[dict(url=page['url'], sha256=page['sha256'], quote=quote)]))
    pi = 'Zhoulai Fu'
    work = 'https://openalex.org/W4407130643'
    row = next(r for r in csv.DictReader((OUT / 'source-paper-records.csv').open()) if r['pi'] == pi and r['openalex'] == work)
    decisions.append(dict(id='stonybrook-korea-only-W4407130643', pi=pi, match=dict(oa=work), decision='hold', reviewed_by='codex-stonybrook-papers-20261207', reviewed_at='2026-12-07',
                          why='This particular authorship names SUNY Korea only. The separately stated US affiliated research role does not change the campus of this paper affiliation. Other explicitly domestic co-affiliated works retain normal admission checks.',
                          evidence=[dict(url=work.replace('https://openalex.org/', 'https://api.openalex.org/works/'), sha256=row['source_sha256'], quote=row['raw_affiliations'])]))
    path = P.reviewed_path('paper-claim-review.json', 'stonybrook', code=OUT.parents[2])
    previous = json.loads(path.read_text()) if path.exists() else dict(version=1, school='stonybrook', decisions=[])
    keep = [d for d in previous['decisions'] if not d['id'].startswith(('stonybrook-domestic-', 'stonybrook-korea-only-'))]
    previous['decisions'] = keep + decisions
    path.write_text(json.dumps(previous, indent=1, ensure_ascii=False) + '\n')
    (OUT / 'campus-review.json').write_text(json.dumps(dict(decisions=decisions), indent=2, ensure_ascii=False) + '\n')
    print('Work-specific campus holds', len(decisions))


if __name__ == '__main__':
    main()
