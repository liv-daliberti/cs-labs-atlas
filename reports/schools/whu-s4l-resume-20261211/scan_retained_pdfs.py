"""Discover possible dated faculty biographies in retained WHU PDFs, offline only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sqlite3
import subprocess

runpy.run_path(str(Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py'), run_name='trusted_school_web_bootstrap')
import atlas_paths as P


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prepare(out):
    assert not out.exists()
    source = Path(__file__).resolve().parents[3]
    remaining_path = Path(__file__).with_name('remaining-phase2.json')
    remaining = {row['person']: row['years'] for row in json.loads(remaining_path.read_text())['people']}
    native = P.data('pis.json', 'whu')
    people = []
    for row in json.loads(native.read_text()):
        if row['pi'] in remaining:
            names = sorted(set(row.get('names', []) + row.get('latinAliases', []) + [row['pi']]))
            people.append(dict(person=row['pi'], needed_years=remaining[row['pi']], native_names=names))
    assert len(people) == len(remaining) == 51
    store = P.store('whu').resolve()
    catalogues = [store / 'catalog.sqlite']
    catalogues.extend(sorted((store / 'backups').glob('catalog*.sqlite')))
    catalogues.extend(sorted((store / 'staged').glob('*/whu/catalog*.sqlite')))
    documents, scans = {}, []
    for catalogue in catalogues:
        with sqlite3.connect(catalogue.as_uri() + '?mode=ro', uri=True) as db:
            rows = db.execute('select id,title,year,doi,file_path,sha256,download_url,downloaded_at '
                              'from works where year in(2019,2020,2021) and file_path is not null').fetchall()
        scans.append(dict(path=str(catalogue), downloaded_target_year_rows=len(rows)))
        for ident, title, year, doi, relative, digest, url, at in rows:
            choices = [catalogue.parent / relative, store / relative]
            path = next((p.resolve() for p in choices if p.is_file() and p.resolve().is_relative_to(store)), None)
            if path is None or not digest:
                continue
            record = dict(id=ident, title=title, year=year, doi=doi, download_url=url, downloaded_at=at)
            document = documents.setdefault(digest, dict(path=str(path), sha256=digest, records=[], catalogues=[]))
            if record not in document['records']:
                document['records'].append(record)
            if str(catalogue) not in document['catalogues']:
                document['catalogues'].append(str(catalogue))
    result = dict(school='whu', native_pis=dict(path=str(native), sha256=sha256(native)),
                  reviewed=dict(path=str(P.reviewed_path('census-overrides-school.json', 'whu', code=source)),
                                sha256=sha256(P.reviewed_path('census-overrides-school.json', 'whu', code=source))),
                  remaining_population=dict(path=str(remaining_path), sha256=sha256(remaining_path)),
                  store_root=str(store), catalogue_scans=scans, people=people, documents=list(documents.values()),
                  canonical_writes=False, network_requests=False, scientific_acceptance=False)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print('PDF_MANIFEST', out, sha256(out), 'unique_documents', len(documents), flush=True)


def name_patterns(name):
    if re.fullmatch(r'[一-鿿]+', name):
        return [re.compile(r'\s*'.join(map(re.escape, name)))]
    if not re.fullmatch(r"[A-Za-z .'-]+", name):
        return []
    words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", name)
    if len(words) < 2:
        return []
    orders = [words, list(reversed(words))]
    # A reversed full-name token probe is only discovery, never a new alias or
    # identity binding. The worker and independent reviewer must read the actual
    # author, affiliation, role and fixed-edition year before proposing credit.
    return [re.compile(r'\b' + r'[\s,.-]+'.join(map(re.escape, order)) + r'\b', re.I) for order in orders]


def scan(args):
    assert sha256(args.manifest) == args.manifest_sha256
    manifest = json.loads(args.manifest.read_text())
    root = P.SCRATCH / 'whu-s4l-resume-20261211'
    out = root / ('pdf-scan-' + os.environ['SLURM_JOB_ID'])
    out.mkdir()
    assert shutil.which('pdftotext'), 'Offline PDF text extractor required'
    people = [(person, [(name, pattern) for name in person['native_names'] for pattern in name_patterns(name)])
              for person in manifest['people']]
    documents = sorted(manifest['documents'], key=lambda d: (
        0 if any(r['year'] == 2020 for r in d['records']) else 1 if any(r['year'] == 2021 for r in d['records']) else 2,
        d['sha256']))
    receipts, candidates = [], []
    for number, document in enumerate(documents, 1):
        path = Path(document['path']).resolve()
        assert path.is_relative_to(Path(manifest['store_root']))
        receipt = dict(path=str(path), sha256=document['sha256'], records=document['records'])
        receipts.append(receipt)
        if not path.is_file() or sha256(path) != document['sha256']:
            receipt['result'] = 'missing_or_changed_original'
            continue
        try:
            result = subprocess.run(['pdftotext', '-layout', str(path), '-'], capture_output=True, timeout=45)
        except subprocess.TimeoutExpired:
            receipt['result'] = 'text_extraction_timeout'
            continue
        receipt.update(returncode=result.returncode, stderr=result.stderr.decode('utf-8', 'replace')[:300])
        if result.returncode:
            receipt['result'] = 'text_extraction_error'
            continue
        text = result.stdout.decode('utf-8', 'replace')
        (out / (document['sha256'] + '.txt')).write_text(text)
        visible = ' '.join(text.split())
        years = {r['year'] for r in document['records']}
        hits = []
        for person, patterns in people:
            if not years.intersection(person['needed_years']):
                continue
            for native_name, pattern in patterns:
                for match in pattern.finditer(visible):
                    context = visible[max(0, match.start() - 180):match.end() + 1000]
                    if not re.search('professor|副教授|教授|作者简介|biograph', context, re.I):
                        continue
                    if not re.search(r'Wuhan\s+University|武汉大学', context, re.I):
                        continue
                    hit = dict(person=person['person'], existing_native_name=native_name,
                               source_name_match=match.group(), context=context, possible_years=sorted(years.intersection(person['needed_years'])))
                    if hit not in hits:
                        hits.append(hit)
        receipt.update(result='extracted', candidate_contexts=len(hits))
        if hits:
            candidates.append(dict(document=document, hits=hits, independent_review='not_started'))
        if number % 25 == 0 or hits:
            print('PDF_SCAN_PROGRESS', number, len(documents), 'candidate_documents', len(candidates), flush=True)
        (out / 'checkpoint.json').write_text(json.dumps(dict(receipts=receipts, candidates=candidates), ensure_ascii=False, indent=2) + '\n')
    final = dict(school='whu', manifest=str(args.manifest), manifest_sha256=args.manifest_sha256,
                 snapshot=os.environ['CS_ATLAS_SNAPSHOT_COMMIT'], receipts=receipts, candidates=candidates,
                 network_requests=False, canonical_writes=False, scientific_acceptance=False,
                 limits='Discovery contexts only. Metadata year, byline inclusion, nearby coauthor rank, reversed name tokens or retrieval date grant no identity or faculty-year fact.')
    (out / 'receipt.json').write_text(json.dumps(final, ensure_ascii=False, indent=2) + '\n')
    print('OFFLINE_PDF_SCAN_FINISHED', out, 'candidate_documents', len(candidates), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', type=Path)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--manifest-sha256')
    args = parser.parse_args()
    if args.prepare:
        prepare(args.prepare)
    else:
        scan(args)
