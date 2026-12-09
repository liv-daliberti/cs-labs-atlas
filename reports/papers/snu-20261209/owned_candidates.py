"""Propose SNU identifiers from original named roster hrefs and retained DBLP XML.

Never binds a PID. Ambiguous source observations and shared/reassigned URLs hold.
"""
import collections
import gzip
import hashlib
import json
import sqlite3
import sys
import unicodedata
import zlib
from urllib.parse import urljoin, urlsplit, unquote

from bs4 import BeautifulSoup
import atlas_paths as P
from dblp_url_binding_school import original_of
import school_web as W


def norm(url):
    p = urlsplit(url)
    host = (p.hostname or '').lower()
    port = p.port
    if port not in (None, 80, 443):
        host += ':' + str(port)
    return host, unquote(p.path).rstrip('/'), p.query


def flat(value):
    return ' '.join(unicodedata.normalize('NFC', value).replace('\u200b', '').split())


def main():
    root = P.SCRATCH / 'snu-papers-20261209'
    assert P.CODE.resolve() == (root / 'private-snu').resolve()
    pis = json.loads((root / 'canonical-before/snu/pis.json').read_text())
    native = {p['pi']: p for p in pis}
    names = collections.defaultdict(set)
    for p in pis:
        for n in p['names']:
            names[n].add(p['pi'])
    source_names = json.loads(P.data('census-name-aliases.json', 'snu').read_text())['source_names']
    source_keys = collections.defaultdict(set)
    for item in source_names:
        for e in item['evidence']:
            key = e['sha256'], e['name_listed'], norm(e.get('profile') or '')
            # A blocked component must not be replaced by a convenient same name.
            source_keys[key].add(item['canonical_name'] if item.get('identity_status') != 'source_record_only' else None)
    observations, unmatched = [], collections.Counter()
    for row in json.loads(P.data('rows.json', 'snu').read_text()):
        key = row['sha256'], row.get('name_listed') or row['name'], norm(row.get('profile') or '')
        owners = source_keys.get(key)
        if owners is None:
            owners = names.get(row['name'], set())
        if len(owners) != 1 or next(iter(owners)) not in native:
            unmatched['unresolved_source_person'] += 1
            continue
        name = next(iter(owners))
        for field in ('profile', 'homepage'):
            value = row.get(field)
            if not value:
                continue
            value = urljoin(original_of(row['capture_url']), value)
            if urlsplit(value).scheme not in ('http', 'https'):
                continue
            observations.append(dict(name=name, url=value, field=field, source=row))
    owners = collections.defaultdict(set)
    for r in observations:
        owners[norm(r['url'])].add(r['name'])
    db = sqlite3.connect(P.data('listings-captures.sqlite', 'snu'))
    bodies, soups = {}, {}

    def card(row):
        source = row['source']
        sha = source['sha256']
        if sha not in bodies:
            found = db.execute('select raw_zlib from captures where sha256=? and http_status=200 and raw_zlib is not null limit 1', (sha,)).fetchone()
            if not found:
                return None
            entity = zlib.decompress(found[0])
            assert hashlib.sha256(entity).hexdigest() == sha
            raw = W.body(found[0])  # archived HTTP entities may themselves be gzip
            bodies[sha] = raw
            soups[sha] = BeautifulSoup(raw, 'html.parser')
        result = []
        base = original_of(source['capture_url'])
        literal_name = flat(source.get('name_listed') or source['name']).rstrip('.')
        for anchor in soups[sha].find_all('a', href=True):
            href = anchor['href']
            if norm(urljoin(base, href)) != norm(row['url']):
                continue
            node = anchor
            for _ in range(6):
                text = flat(node.get_text(' ', strip=True))
                if literal_name and literal_name in text and len(text) <= 1400:
                    result.append(dict(url=source['capture_url'], sha256=sha, quote=text,
                                       literal_href=href, absolute_href=row['url'], observed=source.get('observed'),
                                       raw_card_sha256=hashlib.sha256(str(node).encode()).hexdigest()))
                    break
                node = node.parent
                if node is None:
                    break
        return min(result, key=lambda e: len(e['quote'])) if result else None

    if '--proof-only' in sys.argv:
        wanted = {(r['pi'], norm(r['url'])) for r in json.loads((root / 'homepage-targets.json').read_text())}
        proved = {}
        for row in sorted(observations, key=lambda r: r['source']['year'], reverse=True):
            token = row['name'], norm(row['url'])
            if token not in wanted or token in proved:
                continue
            proof = card(row)
            if proof:
                proved[token] = dict(pi=row['name'], url=row['url'], evidence=proof)
        (root / 'named-roster-homepage-proofs.json').write_text(json.dumps(list(proved.values()), ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(dict(named_roster_homepage_proofs=len(proved), homepage_targets=len(wanted))))
        return
    cache = root / 'dblp-snu-homepages.json.gz'
    records = json.load(gzip.open(cache, 'rt'))['persons']
    by_url = collections.defaultdict(dict)
    for rec in records:
        assert hashlib.sha256(rec['xml'].encode()).hexdigest() == rec['sha256']
        if not rec['disambiguation']:
            for url in rec['urls']:
                by_url[norm(url)][rec['pid']] = rec
    proposals, held = collections.defaultdict(list), []
    seen = set()
    for row in observations:
        key = norm(row['url'])
        matches = by_url.get(key) or {}
        if not matches:
            continue
        if len(owners[key]) != 1 or len(matches) != 1:
            held.append(dict(name=row['name'], url=row['url'], owners=sorted(owners[key]), candidate_pids=sorted(matches), why='URL shared by several native source people or several DBLP records'))
            continue
        rec = next(iter(matches.values()))
        token = row['name'], rec['pid'], key
        if token in seen:
            continue
        proof = card(row)
        if proof is None:
            held.append(dict(name=row['name'], url=row['url'], candidate_pids=[rec['pid']], why='Original named href card not verified'))
            continue
        seen.add(token)
        proposals[row['name']].append(dict(pid=rec['pid'], names=rec['names'], orcid=rec['orcid'],
                                            roster=proof, dblp=dict(url=rec['pid'], sha256=rec['sha256'],
                                                                  quote='<url>' + next(u for u in rec['urls'] if norm(u) == key) + '</url>',
                                                                  dump=P.DBLP_DUMP_FILE), source_year=row['source']['year']))
    result = dict(school='snu', source_cache=str(cache), source_cache_sha256=hashlib.sha256(cache.read_bytes()).hexdigest(),
                  proposals=dict(proposals), held=held, unresolved_observations=dict(unmatched), canonical_writes=False)
    (root / 'owned-pid-proposals.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(proposed_people=len(proposals), proposed_identifiers=sum(len(v) for v in proposals.values()), held=len(held))))
    for name, rows in proposals.items():
        print(json.dumps(dict(name=name, pids=sorted({r['pid'] for r in rows}), record_names=rows[0]['names'],
                              href=rows[0]['roster']['absolute_href'], quote=rows[0]['roster']['quote'][:350]), ensure_ascii=False))


if __name__ == '__main__':
    main()
