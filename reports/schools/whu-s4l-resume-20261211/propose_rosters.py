"""Expose literal WHU dated roster rows as unapproved gap-source proposals."""
import argparse
import email.utils
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import zlib

from bs4 import BeautifulSoup

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P
import school_web as W


def main(args):
    assert not args.out.exists(), 'Retain earlier proposals'
    source = Path(__file__).resolve().parents[3]
    overrides_path = P.reviewed_path('census-overrides-school.json', 'whu', code=source)
    overrides_raw = overrides_path.read_bytes()
    overrides = json.loads(overrides_raw)
    pis_path = P.data('pis.json', 'whu')
    pis_raw = pis_path.read_bytes()
    native_people = {row['pi'] for row in json.loads(pis_raw)}
    population_path = Path(__file__).with_name('population.json')
    population = json.loads(population_path.read_text())
    repair_people = set(population['people'])
    assert population['school'] == 'whu' and len(repair_people) == len(population['people']) == 109
    assert repair_people <= native_people
    searched = {name: set(value.get('unproven_years') or []) for name, value in overrides.items()
                if name in repair_people and value.get('unproven_years')}
    assert set(searched) == repair_people
    previously_proven = {name: {int(year) for evidence in overrides[name].get('gap_year_evidence', [])
                               for year in evidence.get('proves_years', [])} for name in searched}
    needed = {name: years - previously_proven[name] for name, years in searched.items()
              if years - previously_proven[name]}
    manifest_path = args.manifest or Path(__file__).with_name('known-captures.json')
    if args.manifest:
        assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == args.manifest_sha256
    manifest = json.loads(manifest_path.read_text())
    selected = {(r['timestamp'], r['original']) for r in manifest}
    args.out.mkdir(parents=True)
    originals = args.out / 'originals'
    originals.mkdir()
    docs, proposals, known = [], {}, set()
    with sqlite3.connect(args.database.resolve().as_uri() + '?mode=ro', uri=True) as db:
        for cap, ts, original, status, sha, raw, final, note in db.execute(
                'SELECT capture_url,wayback_timestamp,page_url,http_status,sha256,raw_zlib,final_url,note FROM captures ORDER BY wayback_timestamp'):
            if (ts, original) not in selected:
                continue
            known.add((ts, original))
            headers = {k.lower(): v for k, v in json.loads(note or '{}').items()}
            doc = dict(url=cap, original_url=original, timestamp=ts, status=status, sha256=sha,
                       final_url=final, response_headers=headers)
            docs.append(doc)
            if status != 200 or not raw:
                doc['usable'] = False
                continue
            final_match = re.search(r'/web/(\d{14})id_/', final or '')
            if not final_match or final_match[1][:4] != ts[:4]:
                doc.update(usable=False, reason='Actual replay date does not bind the requested year')
                continue
            observed = final_match[1]
            if headers.get('memento-datetime'):
                actual = email.utils.parsedate_to_datetime(headers['memento-datetime']).strftime('%Y%m%d%H%M%S')
                if actual != observed:
                    doc.update(usable=False, reason='Response Memento date differs from final replay URL')
                    continue
            served = zlib.decompress(raw)
            assert hashlib.sha256(served).hexdigest() == sha
            raw_path = originals / (sha + '.raw')
            raw_path.write_bytes(served)
            soup = BeautifulSoup(W.body(raw), 'html.parser')
            rows = []
            for tr in soup.select('table tr'):
                a, b = tr.select_one('td.w1 a[href]'), tr.select_one('td.w4')
                if not a or not b:
                    continue
                if not re.search(r'(?:^|/)teacherinfo\.aspx\?id=\d+', a['href']):
                    continue
                name, rank = ' '.join(a.stripped_strings), ' '.join(b.stripped_strings)
                quote = ' '.join(tr.get_text(' ', strip=True).split())
                row = dict(name=name, rank=rank, quote=quote, profile_href=a['href'])
                rows.append(row)
                year = int(observed[:4])
                if year not in needed.get(name, set()) or not re.fullmatch(r'(?:副)?教授', rank):
                    continue
                evidence = dict(url=cap, sha256=sha, quote=quote, observed=observed,
                                kind='department_roster_other_copy', proves_years=[year],
                                source_file=str(raw_path), original_url=original,
                                profile_href=a['href'])
                person = proposals.setdefault(name, dict(before_unproven_years=sorted(needed[name]), evidence=[]))
                if evidence not in person['evidence']:
                    person['evidence'].append(evidence)
            doc.update(usable=bool(rows), source_file=str(raw_path), literal_rows=rows,
                       literal_row_count=len(rows), acceptance='unreviewed')
    for name, person in proposals.items():
        proposed = {year for e in person['evidence'] for year in e['proves_years']}
        person['proposed_proven_years'] = sorted(proposed)
        person['remaining_unproven_years'] = sorted(needed[name] - proposed)
    result = dict(school='whu', baseline_reviewed=dict(path=str(overrides_path), sha256=hashlib.sha256(overrides_raw).hexdigest()),
                  baseline_pis=dict(path=str(pis_path), sha256=hashlib.sha256(pis_raw).hexdigest()),
                  repair_population=dict(path=str(population_path), sha256=hashlib.sha256(population_path.read_bytes()).hexdigest()),
                  manifest=dict(path=str(manifest_path.resolve()), sha256=hashlib.sha256(manifest_path.read_bytes()).hexdigest()),
                  source_database=str(args.database.resolve()), selected_captures=len(selected),
                  observed_captures=len(known), not_yet_captured=sorted(selected - known), source_documents=docs,
                  proposals=proposals, proposed_proven_pi_years=sum(len(x['proposed_proven_years']) for x in proposals.values()),
                  baseline_unresolved_people=len(needed),
                  proposed_fully_closed_people=sum(not x['remaining_unproven_years'] for x in proposals.values()),
                  independent_review='pending', canonical_writes=False,
                  limitations='Same-year literal professor/associate-professor rows only; lecturer rows grant nothing. No interval, identity, rank change or paper-admission override is granted.')
    (args.out / 'source-proposal.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('source_documents', 'proposals')}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--manifest-sha256')
    main(parser.parse_args())
