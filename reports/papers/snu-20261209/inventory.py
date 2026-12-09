"""Report the verified private SNU candidate by lab."""
import csv
import hashlib
import json
from pathlib import Path

import atlas_paths as P

ROOT = P.SCRATCH / 'snu-papers-20261209'
DEST = Path(__file__).resolve().parent
fields = ('school', 'pi', 'lab_papers_before', 'lab_papers', 'paper_links_change', 'reviewed_periods', 'listing_years', 'dblp_ids', 'reviewed_openalex_ids', 'orcid_ids', 'verified_works', 'gap_context')
baseline = {p['pi']: p['counts']['labPapers'] for p in json.loads((ROOT / 'canonical-before/snu/pis.json').read_text())}
rows, sources = [], {}
for school in ('snu',):
    path = (Path(json.loads((ROOT / 'native-receipt.json').read_text())['outputs']['pis.json']['path'])
            if school == 'snu' else P.data('pis.json', school))
    pis = json.loads(path.read_text())
    sources[school] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                           context='verified private candidate; promotion is separately receipted' if school == 'snu' else 'canonical native inventory',
                           labs=len(pis), labs_with_papers=sum(bool(p['counts']['labPapers']) for p in pis),
                           lab_paper_links=sum(p['counts']['labPapers'] for p in pis))
    for p in pis:
        count = p['counts']['labPapers']
        anchors = any(p.get(k) for k in ('dblp', 'reviewedOpenAlex', 'orcid'))
        rows.append(dict(school=school, pi=p['pi'], lab_papers_before=baseline[p['pi']], lab_papers=count,
                         paper_links_change=count-baseline[p['pi']], reviewed_periods=len(p['periods']),
                         listing_years=';'.join(map(str, sorted({s['year'] for s in p['listings']}))),
                         dblp_ids=';'.join(p['dblp']), reviewed_openalex_ids=';'.join(p['reviewedOpenAlex']),
                         orcid_ids=';'.join(p['orcid']), verified_works=p['counts']['verifiedWorks'],
                         gap_context='' if count else ('Identity evidence remains unresolved' if not anchors else 'Identity bound; no paper passes all current identity, affiliation, appointment and paper-type rules')))
for name, selected in (('lab-paper-coverage.csv', rows), ('remaining-paper-gaps.csv', [r for r in rows if not r['lab_papers']])):
    with (DEST / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(selected)
(DEST / 'coverage-sources.json').write_text(json.dumps(sources, indent=2) + '\n')
print(json.dumps(sources, indent=2))
