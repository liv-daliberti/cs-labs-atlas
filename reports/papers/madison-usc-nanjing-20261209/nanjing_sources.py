"""Inventory retained original profile bodies and literal teacher-home links."""
import argparse
import collections
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit
import zlib

module_path = Path(os.environ['CS_ATLAS_TOOLS']) / 'pi_fulltext_affiliation.py'
spec = importlib.util.spec_from_file_location('_nanjing_source_bootstrap', module_path)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)
import atlas_paths as P  # noqa: E402
from bs4 import BeautifulSoup  # noqa: E402
import school_config as S  # noqa: E402
import school_web as W  # noqa: E402

ROOT = P.SCRATCH / 'nanjing-papers-under20-20261209'


def read_body(row):
    blob = row['blob']
    try:
        original = zlib.decompress(blob)
    except zlib.error:
        original = blob
    assert hashlib.sha256(original).hexdigest() == row['sha256'], (row['url'], row['sha256'])
    decoded = gzip.decompress(original) if original.startswith(b'\x1f\x8b') else original
    return decoded


def cache_rows():
    sources = list(P.school_part('nju', 'raw').glob('*captures*.sqlite'))
    sources += list(P.school_part('nju', 'listings-raw').glob('*.sqlite'))
    for source in sources:
        with sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True) as con:
            tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
            for table, url_col, body_col, status_col in (
                ('live', 'url', 'raw_zlib', 'status'),
                ('captures', 'capture_url', 'raw_zlib', 'http_status'),
                ('captures', 'url', 'content', 'status'),
            ):
                if table not in tables:
                    continue
                cols = {r[1] for r in con.execute(f'pragma table_info({table})')}
                if not {url_col, body_col, status_col, 'sha256'} <= cols:
                    continue
                alternate = 'page_url' if 'page_url' in cols else 'final_url' if 'final_url' in cols else url_col
                query = f'select {url_col},{alternate},sha256,{body_col} from {table} where {status_col}=200 and {body_col} is not null'
                for url, other_url, digest, blob in con.execute(query):
                    yield dict(url=url, alternate_url=other_url, sha256=digest, blob=blob,
                               source=str(source), table=table)


def inventory():
    native = json.loads((ROOT / 'baseline' / 'nju' / 'pis.json').read_text())
    owners = collections.defaultdict(set)
    for pi in native:
        for name in set(pi['names'] + [pi['pi']]):
            owners[name].add(pi['pi'])
    targets = {}

    def add(pi, url, evidence):
        if not url or not url.startswith(('http://', 'https://')):
            return
        entry = targets.setdefault((pi, url), dict(pi=pi, url=url, ownership_candidates=[]))
        if evidence not in entry['ownership_candidates']:
            entry['ownership_candidates'].append(evidence)

    for pi in native:
        add(pi['pi'], (pi.get('lab') or {}).get('url'), dict(kind='native_lab_url', pi=pi['pi']))
    census = json.loads(P.data('census-faculty.json', 'nju').read_text())['faculty']
    for person in census:
        if len(owners[person['name']]) == 1:
            add(next(iter(owners[person['name']])), person.get('profile_url'), dict(kind='accepted_census_profile', name=person['name']))
    listing_rows = json.loads(P.data('rows.json', 'nju').read_text())
    for row in listing_rows:
        for name in dict.fromkeys([row.get('name'), row.get('actual_name')]):
            if len(owners[name]) == 1 and row.get('profile'):
                add(next(iter(owners[name])), row['profile'], dict(kind='named_roster_profile_candidate',
                    name=name, source_url=row.get('url'), source_sha256=row.get('sha256'), observed=row.get('observed'),
                    year=row.get('year')))
    bodies = list(cache_rows())
    api_versions, invalid = [], []
    for page in bodies:
        if 'generalQuery' not in page['url']:
            continue
        try:
            data = json.loads(read_body(page))
        except (AssertionError, ValueError, OSError) as error:
            invalid.append(dict(url=page['url'], sha256=page['sha256'], why=str(error)))
            continue
        entries = data.get('data', []) if isinstance(data, dict) else []
        if not isinstance(entries, list):
            continue
        linked = 0
        for person in entries:
            if not isinstance(person, dict):
                continue
            name, url = person.get('title'), person.get('cnUrl')
            if len(owners[name]) == 1 and url:
                add(next(iter(owners[name])), url, dict(kind='literal_named_teacher_api', name=name,
                    source_url=page['url'], source_sha256=page['sha256'], source_store=page['source'], quote=person))
                linked += 1
        api_versions.append(dict(url=page['url'], sha256=page['sha256'], entries=len(entries), linked_targets=linked))
    approved_path = ROOT / 'approved-follow-sources.json'
    if approved_path.exists():
        approved = json.loads(approved_path.read_text())
        assert approved.get('reviewed_by') and approved.get('why')
        for item in approved['targets']:
            add(item['pi'], item['url'], dict(kind='reviewed_literal_fetch_candidate',
                source_url=item['source_url'], source_sha256=item['source_sha256'],
                literal_label=item['literal_label'], candidate_kind=item['kind']))
    text_dir = ROOT / 'source-text'
    text_dir.mkdir(exist_ok=True)
    pages, seen = [], set()
    wanted = collections.defaultdict(list)
    for target in targets.values():
        wanted[target['url']].append(target['pi'])
    for page in bodies:
        names = set(wanted.get(page['url'], []) + wanted.get(page['alternate_url'], []))
        if not names or (page['url'], page['sha256']) in seen:
            continue
        seen.add((page['url'], page['sha256']))
        try:
            raw = read_body(page)
        except (AssertionError, OSError) as error:
            invalid.append(dict(url=page['url'], sha256=page['sha256'], why=str(error)))
            continue
        if raw.startswith(b'%PDF'):
            continue
        soup = BeautifulSoup(raw, 'html.parser')
        for node in soup(['script', 'style', 'noscript']):
            node.decompose()
        text = ' '.join(soup.get_text(' ', strip=True).split())
        text_path = text_dir / (page['sha256'] + '.txt')
        text_path.write_text(text)
        links = [dict(url=link.get('href'), label=link.get_text(' ', strip=True)) for link in soup.find_all('a', href=True)]
        pages.append({**{k: v for k, v in page.items() if k != 'blob'}, 'pi_candidates': sorted(names),
                      'text_path': str(text_path), 'text_sha256': hashlib.sha256(text.encode()).hexdigest(),
                      'links': links, 'title': soup.title.get_text(' ', strip=True) if soup.title else None})
    present = {name for page in pages for name in page['pi_candidates']}
    saved_urls = {url for page in pages for url in (page['url'], page['alternate_url']) if url}
    uncovered = [target for target in targets.values() if target['url'] not in saved_urls]
    result = dict(status='Source inventory and ownership candidates only; no aliases or identities accepted',
                  targets=list(targets.values()), pages=pages, api_versions=api_versions, invalid_sources=invalid,
                  labs=len(native), labs_with_saved_profile=len(present), uncovered_targets=uncovered,
                  labs_without_target=[pi['pi'] for pi in native if not any(t['pi'] == pi['pi'] for t in targets.values())])
    (ROOT / 'profile-source-inventory.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(targets=len(targets), saved_pages=len(pages), labs_with_saved_profile=len(present),
                          uncovered_targets=len(uncovered), invalid_sources=len(invalid))))


def capture():
    packet = json.loads((ROOT / 'profile-source-inventory.json').read_text())
    con = W.con('nju')
    seen, counts = set(), collections.Counter()
    for target in packet['uncovered_targets']:
        url = target['url']
        if url in seen:
            continue
        seen.add(url)
        host = urlsplit(url).hostname
        if S.host_use('nju', host) != 'live':
            counts['charter_deferred'] += 1
            continue
        with W.shared_origin_slot(host, 2):
            result = W.live(con, url, min_delay=2)
        counts[str(result[0]) if result else 'policy_deferred'] += 1
        print(json.dumps(dict(pi=target['pi'], url=url, status=result[0] if result else None, counts=dict(counts)), ensure_ascii=False), flush=True)
    print(json.dumps(dict(complete=True, attempted=len(seen), counts=dict(counts))), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('inventory', 'capture'))
    args = parser.parse_args()
    assert P.CODE.resolve() == (ROOT / 'private-nju').resolve()
    inventory() if args.action == 'inventory' else capture()
