"""Collect retained original sources for every remaining UESTC Stage 5 case.

No identity decisions or scientific inputs are written. Source links remain
unreviewed leads; name or title matches alone grant no authorship identity.
"""
import argparse
import collections
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
from urllib.parse import urljoin, urlsplit


def read(path):
    return json.loads(Path(path).read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    tools = Path(os.environ['CS_ATLAS_TOOLS'])
    spec = importlib.util.spec_from_file_location('school_web', tools / 'school_web.py')
    bootstrap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bootstrap)
    import atlas_paths as P
    import lab_websites as L
    from bs4 import BeautifulSoup

    snapshot = read(P.CODE / 'reports/schools/easy-wins-20261126/snapshot-ranked.json')
    row = next(r for r in snapshot['rows'] if r['school'] == 'uestc')
    findings = row['gates']['5']['items']
    people = sorted({f.split(': ', 1)[0] for f in findings if ': ' in f})
    packets = read(P.SCRATCH / 'uestc-1201/packets.json')
    proposals = read(P.SCRATCH / 'first40-stage05-20261203/uestc/identity-proposals.json')
    pis = {p['name']: p for p in proposals['source_pis']}
    register = {p['pi']: p for p in read(P.data('lab-websites.json', 'uestc'))['labs']}
    sources = collections.defaultdict(list)
    for name in people:
        for page in packets.get(name, {}).get('pages', []):
            if page.get('url') and page.get('sha256'):
                sources[name].append({k: v for k, v in page.items() if k != 'excerpt'})
        basis = (pis.get(name) or {}).get('pi_basis') or {}
        if basis.get('url') and basis.get('sha256'):
            sources[name].append(basis)
        website = register.get(name, {})
        if website.get('url') and website.get('sha256'):
            sources[name].append({k: website[k] for k in ('url', 'sha256')})
        for check in website.get('checks', []):
            if check.get('sha256') and (check.get('capture_url') or check.get('url')):
                sources[name].append(dict(check, url=check.get('capture_url') or check['url']))
    owners = collections.defaultdict(set)
    for name, entries in sources.items():
        for source in entries:
            owners[source['sha256']].add(name)
    args.output.mkdir(parents=True, exist_ok=False)
    store = sqlite3.connect(args.output / 'sources.sqlite')
    store.execute('create table originals (sha256 text primary key, body blob, source_db text, source_table text, metadata text)')
    originals = {}
    for filename in ('school-captures.sqlite', 'cs-related-captures.sqlite', 'labpage-audit-captures.sqlite',
                     'labpage-captures.sqlite', 'pubs-pages.sqlite'):
        path = P.data(filename, 'uestc')
        if not path.exists():
            continue
        with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as connection:
            connection.row_factory = sqlite3.Row
            for table in ('live', 'captures', 'pages'):
                columns = {r[1] for r in connection.execute('pragma table_info(' + table + ')')}
                blob = next((c for c in ('raw_zlib', 'content') if c in columns), None)
                status = next((c for c in ('http_status', 'status') if c in columns), None)
                if not blob or not status or 'sha256' not in columns:
                    continue
                missing = sorted(set(owners) - set(originals))
                for start in range(0, len(missing), 200):
                    batch = missing[start:start + 200]
                    query = 'select * from ' + table + ' where sha256 in (' + ','.join('?' for _ in batch) + ')'
                    for record in connection.execute(query, batch):
                        if record[status] != 200 or not record[blob]:
                            continue
                        body = L.capture_body_view(record[blob])
                        digest = hashlib.sha256(body).hexdigest()
                        if digest != record['sha256']:
                            continue
                        metadata = {k: record[k] for k in record.keys() if k != blob and not isinstance(record[k], bytes)}
                        store.execute('insert or ignore into originals values (?,?,?,?,?)',
                                      (digest, body, str(path), table, json.dumps(metadata, ensure_ascii=False)))
                        soup = BeautifulSoup(body, 'html.parser')
                        links = [dict(text=a.get_text(' ', strip=True), href=a['href']) for a in soup.find_all('a', href=True)]
                        for tag in soup(['script', 'style', 'nav', 'footer']):
                            tag.decompose()
                        originals[digest] = dict(text=' '.join(soup.get_text(' ', strip=True).split()), links=links,
                                                 metadata=metadata, source_db=str(path), source_table=table)
    store.commit()
    store.close()
    cases = []
    for name in people:
        pages, seen, leads = [], set(), []
        for source in sources[name]:
            digest = source['sha256']
            if (source['url'], digest) in seen:
                continue
            seen.add((source['url'], digest))
            original = originals.get(digest)
            entry = dict(source=source, original_available=original is not None,
                         shared_between_people=sorted(owners[digest]))
            if original:
                entry.update(original)
                base = re.sub(r'^https?://web.archive.org/web/\d+(?:id_)?/', '', source['url'])
                for link in original['links']:
                    target = urljoin(base, link['href'])
                    host = urlsplit(target).hostname or ''
                    if re.search(r'论文|成果|publication|research|DBLP|ORCID|主页|homepage|CV\b', link['text'], re.I) \
                            or host in {'dblp.org', 'www.dblp.org', 'orcid.org'}:
                        leads.append(dict(source_sha256=digest, source_url=source['url'],
                                          literal_href=link['href'], link_text=link['text'], url=target))
            pages.append(entry)
        cases.append(dict(pi=name, findings=[f for f in findings if f.startswith(name + ': ')],
                          prior_profile=pis.get(name), sources=pages, literal_links=leads,
                          outcome='unreviewed', identity_accepted=False))
    board = dict(school='uestc', prepared_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                 findings=len(findings), people=len(people), source_originals=len(originals),
                 people_with_originals=sum(any(s['original_available'] for s in c['sources']) for c in cases),
                 source_store='sources.sqlite', canonical_writes=0, cases=cases)
    with (args.output / 'source-board.json').open('x') as stream:
        json.dump(board, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({k: v for k, v in board.items() if k != 'cases'}))


if __name__ == '__main__':
    main()
