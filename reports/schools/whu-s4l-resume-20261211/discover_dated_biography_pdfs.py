"""Offline source leads from existing accepted DBLP PIDs and retained sweep pages."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import sqlite3
import zlib

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def doi_key(value):
    return str(value or '').lower().removeprefix('https://doi.org/').removeprefix('http://doi.org/')


def main():
    root = P.SCRATCH / 'whu-s4l-resume-20261211'
    out = root / ('dated-bio-discovery-' + os.environ['SLURM_JOB_ID'])
    out.mkdir()
    native_file = P.data('pis.json', 'whu')
    dump_file = P.data('dblp-dump-persons-school.json.gz', 'whu')
    sweep_file = P.data('openalex-sweep.sqlite', 'whu')
    remaining_file = Path(__file__).with_name('remaining-phase4.json')
    remaining = json.loads(remaining_file.read_text())
    people = {row['pi']: row for row in json.loads(native_file.read_text())}
    dump = json.loads(gzip.decompress(dump_file.read_bytes()))
    cases, by_doi = [], {}
    for target in remaining['people']:
        native = people[target['person']]
        for pid in native.get('dblpPids', []):
            key = 'https://dblp.org/pid/' + pid
            person = dump['persons'].get(key)
            if person is None:
                continue
            for pub in person.get('pubs', []):
                if int(pub.get('year', 0)) not in target['years']:
                    continue
                case = dict(person=target['person'], missing_year=int(pub['year']), accepted_pid=key,
                            person_record_sha256=person.get('record_sha256'),
                            publication=pub, locations=[])
                cases.append(case)
                for doi in pub.get('dois', []):
                    by_doi.setdefault(doi_key(doi), []).append(case)
    scanned, matched = 0, 0
    with sqlite3.connect(sweep_file.resolve().as_uri() + '?mode=ro', uri=True) as db:
        for year, page, fetched_at, body in db.execute(
                'select year,page,fetched_at,body from pages where year in (2019,2020,2021) order by year,page'):
            raw = zlib.decompress(body)
            document = json.loads(raw)
            works = document if isinstance(document, list) else document.get('results', [])
            for work in works:
                scanned += 1
                hits = by_doi.get(doi_key(work.get('doi')), [])
                if not hits:
                    continue
                matched += 1
                locations = work.get('locations', []) + [work.get('best_oa_location'), work.get('primary_location')]
                urls = {}
                for loc in locations:
                    if loc and loc.get('pdf_url'):
                        urls[loc['pdf_url']] = loc
                for case in hits:
                    case['locations'].append(dict(source_page_year=year, source_page=page,
                                                  source_fetched_at=fetched_at,
                                                  source_page_sha256=hashlib.sha256(raw).hexdigest(),
                                                  work_id=work.get('id'), doi=work.get('doi'),
                                                  publication_year=work.get('publication_year'),
                                                  title=work.get('title'), pdf_locations=list(urls.values())))
    result = dict(school='whu', snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'],
                  native_file=str(native_file), native_sha256=digest(native_file),
                  dump_file=str(dump_file), dump_sha256=digest(dump_file),
                  sweep_file=str(sweep_file), remaining_file=str(remaining_file),
                  remaining_sha256=digest(remaining_file), cases=cases,
                  publication_cases=len(cases), scanned_works=scanned, matched_dois=matched,
                  cases_with_pdf=sum(any(x['pdf_locations'] for x in c['locations']) for c in cases),
                  limitations='Offline exact DOI source discovery only. Existing accepted PID retained; '
                              'no new identity, publication admission, year proof or source download. '
                              'Every PDF requires actual fixed edition/date and own named role review.',
                  network_requests=0, scientific_acceptance=False, canonical_writes=False)
    target = out / 'source-leads.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(path=str(target), sha256=digest(target), cases=len(cases),
                          matched_dois=matched, cases_with_pdf=result['cases_with_pdf'])), flush=True)


if __name__ == '__main__':
    main()
