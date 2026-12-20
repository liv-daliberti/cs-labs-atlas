"""Read-only bindings for the finite496 CMU home source-family review.

An API faculty affiliation supports that unit, not a primary tenure line. Missing
originals and degree/adviser metadata are never affirmative home verification.
"""
import collections
import gzip
import hashlib
import html
import json
import re
import sqlite3
import unicodedata
import zlib

from bs4 import BeautifulSoup
import atlas_paths as P

API_SHA = '98f4ff9e6d88d80f6b29efea8e5a09919ca046c9d3d79d0414d4e7fffcb408d3'
UNIT = {'Computer Science Department': 'CSD', 'Robotics Institute': 'RI',
        'Human-Computer Interaction Institute': 'HCII', 'Software and Societal Systems Department': 'S3D',
        'ECE: Electrical & Computer Engineering': 'ECE', 'Language Technologies Institute': 'LTI',
        'Ray and Stephanie Lane Computational Biology Department': 'CBD', 'Machine Learning Department': 'MLD',
        'Mechanical Engineering': 'MechE', 'Heinz General & Administrative': 'Heinz',
        'Biological Sciences': 'Biological Sciences', 'Statistics': 'Statistics & Data Science',
        'Mathematical Sciences': 'Mathematical Sciences', 'Tepper School of Business': 'Tepper',
        'Psychology': 'Psychology', 'CEE: Civil & Environmental Engineering': 'CEE',
        'EPP: Engineering & Public Policy': 'EPP', 'EPP:Engineering & Public Policy': 'EPP',
        'SDS: Social & Decision Sciences': 'Social and Decision Sciences',
        'SDS: Social and Decision Sciences': 'Social and Decision Sciences',
        'Philosophy': 'Philosophy', 'Design': 'Design', 'Architecture': 'Architecture'}


def fold(name):
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFKD', name).casefold()))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    base = P.SCRATCH / 'cmu-stage06-20261220'
    out = base / 'homes-original-inventory.json'
    assert not out.exists(), 'Preserve the prior inventory'
    inputs = {n: P.data(n, 'cmu') for n in ['home-departments-school.json', 'census-faculty.json', 'pis.json']}
    homes, census, pis = [json.loads(inputs[n].read_text()) for n in inputs]
    assert len(homes) == 496
    stores = []
    for name, _, _, _ in P.DATA_FILES:
        if name.endswith('captures.sqlite'):
            p = P.data(name, 'cmu')
            if p.exists() and p not in stores:
                stores.append(p)
    cache = {}

    def original(digest):
        if digest in cache:
            return cache[digest]
        for path in stores:
            with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as con:
                con.row_factory = sqlite3.Row
                for table, in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                    if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', table):
                        continue
                    columns = {r[1] for r in con.execute('PRAGMA table_info(' + table + ')')}
                    blobs = [b for b in ['content', 'raw_zlib', 'body'] if b in columns]
                    if 'sha256' not in columns or not blobs:
                        continue
                    for record in con.execute('SELECT * FROM ' + table + ' WHERE sha256=?', (digest,)):
                        row = dict(record)
                        for blob in blobs:
                            data = row.get(blob)
                            if data is None:
                                continue
                            if isinstance(data, str):
                                data = data.encode()
                            choices = [('raw', data)]
                            for encoding, decode in [('zlib', zlib.decompress), ('gzip', gzip.decompress)]:
                                try:
                                    choices.append((encoding, decode(data)))
                                except (OSError, zlib.error, EOFError):
                                    pass
                            for encoding, raw in choices:
                                if hashlib.sha256(raw).hexdigest() == digest:
                                    receipt = {k: row.get(k) for k in ['id', 'url', 'page_url', 'capture_url', 'fetched_at', 'observed', 'status', 'http_status', 'content_type'] if k in row}
                                    receipt.update(store=str(path), table=table, sha256=digest, decoded_from=encoding)
                                    cache[digest] = (raw, receipt)
                                    return cache[digest]
        cache[digest] = (None, dict(sha256=digest, exact_original_unavailable=True))
        return cache[digest]

    def verify(evidence):
        digest = evidence.get('sha256')
        if not digest:
            return dict(exact_original_unavailable=True, reason='no recorded hash')
        raw, receipt = original(digest)
        if raw is None:
            return receipt
        result = dict(receipt, raw_hash_verified=True)
        if raw.lstrip().startswith(b'%PDF'):
            result.update(quote_verification='PDF metadata not read by this inventory')
        else:
            text = raw.decode('utf-8', 'replace')
            visible = BeautifulSoup(text, 'html.parser').get_text(' ', strip=True) if '<' in text[:1000] else text
            quote = evidence.get('quote') or ''
            norm = lambda s: re.sub(r'\s+', ' ', html.unescape(s)).strip()
            result['recorded_quote_literal_in_raw_or_visible'] = bool(quote) and (norm(quote) in norm(text) or norm(quote) in norm(visible))
        return result

    raw, api_receipt = original(API_SHA)
    assert raw is not None
    api = json.loads(raw)['data']
    index = collections.defaultdict(list)
    for row in api:
        if row.get('aff') == 'Faculty':
            index[fold(row.get('n') or '')].append(row)
    aliases, faculty = collections.defaultdict(set), collections.defaultdict(list)
    for row in census:
        aliases[row['name']].update([row['name']] + row.get('aliases', []) + [row.get('structure_name') or ''])
        faculty[row['name']].append(row)
    native = {}
    for row in pis:
        for name in [row['pi']] + row.get('names', []):
            aliases[name].update([row['pi']] + row.get('names', []))
            native[name] = row
    cases = []
    for home in homes:
        name = home['name']
        hits = {r['id']: r for alias in aliases[name] or {name} for r in index.get(fold(alias), [])}
        api_match = None
        if len(hits) == 1:
            row = next(iter(hits.values()))
            units = list(dict.fromkeys(UNIT.get(html.unescape(u), html.unescape(u)) for u in row.get('dept', [])))
            api_match = dict(record={k: row.get(k) for k in ['id', 'n', 'aff', 'titl', 'dept']}, units=units,
                             accepted_home_named=home['home_department'] in units,
                             qualification='Literal faculty-unit associations only. No formal primary, equal ranked appointments or absence inferred from this API.')
        evidence = home.get('evidence') or {}
        url = evidence.get('url') or ''
        family = ('student_degree_or_adviser_metadata' if re.search(r'api\.figshare|reports-archive|thesis|dissertation', url, re.I)
                  else 'department_or_owned_page')
        candidates = []
        for row in faculty[name]:
            candidates.extend(row.get('sources') or [])
        candidates.extend(native.get(name, {}).get('listings') or [])
        candidates = [r for r in candidates if r.get('sha256') and r.get('quote') and re.search(r'professor|faculty|department', r['quote'], re.I) and re.search(r'profile|dept_listing|faculty', r.get('kind') or '', re.I) and 'api/v1/' not in r.get('url', '')]
        candidates.sort(key=lambda r: ('profile' in (r.get('kind') or ''), str(r.get('year') or r.get('observed') or '')), reverse=True)
        selected, seen = [], set()
        for candidate in candidates:
            if candidate['sha256'] not in seen:
                selected.append(dict(evidence=candidate, verification=verify(candidate)))
                seen.add(candidate['sha256'])
            if len(selected) == 2:
                break
        cases.append(dict(name=name, before=home, primary_source_family=family,
                          primary_original=verify(evidence), api_match=api_match,
                          ranked_source_candidates=selected,
                          disposition='pending human source-family interpretation; no automatic home mutation or affirmative primary verification'))
    result = dict(school='cmu', reviewer='codex-cmu-homes-review-20261220',
                  source_fact_inventory_only=True, all496_primary_appointments_verified=False,
                  bindings={n: dict(path=str(p), sha256=sha(p)) for n, p in inputs.items()},
                  directory_api_receipt=api_receipt, cases=cases,
                  counts=dict(rows=len(cases), primary_original_recovered=sum(r['primary_original'].get('raw_hash_verified', False) for r in cases),
                              api_exact_alias_matches=sum(bool(r['api_match']) for r in cases),
                              api_home_affiliation_supported=sum(bool(r['api_match'] and r['api_match']['accepted_home_named']) for r in cases),
                              alternate_source_contexts=sum(len(r['ranked_source_candidates']) for r in cases)),
                  source_receipts={h: receipt for h, (_, receipt) in cache.items()},
                  scientific_inputs_or_native_written=False, new_network_used=False)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(result['counts']))


if __name__ == '__main__':
    main()
