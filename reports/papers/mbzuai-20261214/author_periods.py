"""Serialize only explicit unqualified professor-role intervals from originals.

Affiliated, adjunct, laureate, seasonal, future, research, postdoctoral and
administrative facts stay separately retained; they never become a paid or
ladder appointment by implication. Existing listing observations remain evidence.
"""
import collections
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P

out = Path(os.environ['MBZUAI_REPORT'])
source = out.parent.parent / 'mbzuai-independent-dates-20261214/explicit-appointment-source-facts-v1.json'
assert hashlib.sha256(source.read_bytes()).hexdigest() == '2c597d2f45e983185c1b9cb3d06c6a3b4f91e285bfc5d95627494d5dbe47cfee'
facts = json.loads(source.read_text())
pis = {p['pi']: p for p in json.loads((out / 'before-pis.json').read_text())}
groups, held = collections.defaultdict(list), []
for fact in facts['facts']:
    role = fact['source_stated_role']
    if (fact['kind'] != 'faculty_role_statement' or not re.fullmatch(r'\d{4}(?:-\d{2}){0,2}', fact['source_asserted_start'])
            or re.search(r'affiliat|adjunct|laureate', role, re.I)):
        held.append(dict(fact_id=fact['fact_id'], pi=fact['pi'], role=role, source_kind=fact['kind'],
                         why='Retain exact qualified, conflicting or non-faculty context; not serialized as an unqualified professor interval.'))
        continue
    groups[fact['pi']].append(fact)

periods = []
for name, rows in groups.items():
    assert name in pis
    evidence, confirmed = [], []
    for fact in rows:
        for item in fact['evidence']:
            raw = Path(item['local_original']).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == item['sha256']
            text = subprocess.check_output(['pdftotext', '-layout', item['local_original'], '-'], text=True) if raw.startswith(b'%PDF') else BeautifulSoup(raw, 'html.parser').get_text(' ', strip=True)
            assert ' '.join(item['quote'].split()) in ' '.join(text.split()), (name, 'literal role quote')
            stamp = re.search(r'/web/(\d{8})\d*', item.get('capture_url') or item['url'])
            date = '-'.join([stamp[1][:4], stamp[1][4:6], stamp[1][6:8]]) if stamp else item['observed'][:10]
            document_date = fact.get('source_document_date')
            if document_date and re.fullmatch(r'\d{4}(?:-\d{2}){0,2}', document_date):
                date = min(date, document_date)
            confirmed.append(date)
            evidence.append({k: v for k, v in item.items() if k != 'local_original'})
    latest = max(rows, key=lambda f: f['source_asserted_start'])
    assert latest['source_asserted_end'] is None or str(latest['source_asserted_end']).lower() in {'present', 'ongoing', 'current', 'now'}
    start = min(f['source_asserted_start'] for f in rows)
    asof = max(confirmed)
    earlier = [r for r in pis[name].get('listings', []) if r['year'] < int(start[:4])]
    periods.append(dict(id='mbzuai_explicit_' + re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_') + '_' + start.replace('-', '_'),
                        name=name, facultyStart=start, facultyEnd=None, ongoingAsOf=asof,
                        facultyLastConfirmed=asof, asof=asof, kind='explicit_source_stated_professor_role', evidence=evidence,
                        source_stated_rank_steps=[dict(role=f['source_stated_role'], start=f['source_asserted_start'],
                                                     end=f['source_asserted_end'], fact_id=f['fact_id']) for f in rows],
                        earlier_separately_ranked_listing_observations=earlier,
                        constraints=[c for f in rows for c in f['constraints']],
                        reviewed_by='codex-mbzuai-1214', reviewed_on='2026-12-14',
                        why='Literal professor-role start and ongoing/current source, with original date precision. Explicit adjacent rank steps retain their stated boundaries. No earlier role, tenure status, exclusivity or departure inferred. Earlier separately ranked observations are retained, not disproved.'))
destination = P.reviewed_path('faculty-periods.json', 'mbzuai', code=Path.cwd())
destination.write_text(json.dumps(periods, ensure_ascii=False, indent=2) + '\n')
(out / 'period-source-disposition.json').write_text(json.dumps(dict(serialized_people=len(periods), held_role_facts=held), ensure_ascii=False, indent=2) + '\n')
print(json.dumps(dict(periods=len(periods), held_qualified_facts=len(held))))
