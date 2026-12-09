"""Propose literal follow links, then capture only an explicitly reviewed URL list."""
import argparse
import collections
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urljoin, urlsplit

spec = importlib.util.spec_from_file_location('_nanjing_source_helpers', Path(__file__).with_name('nanjing_sources.py'))
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)
P, S, W, ROOT = sources.P, sources.S, sources.W, sources.ROOT


def propose():
    packet = json.loads((ROOT / 'profile-source-inventory.json').read_text())
    known = collections.defaultdict(set)
    for target in packet['targets']:
        known[target['url']].add(target['pi'])
    output, seen = [], set()

    def add(pi, url, parent, digest, label, kind):
        if not url.startswith(('https://', 'http://')) or (pi, url) in seen:
            return
        seen.add((pi, url))
        output.append(dict(pi=pi, url=url, source_url=parent, source_sha256=digest, literal_label=label, kind=kind,
                           charter_use=S.host_use('nju', urlsplit(url).hostname)))

    with sqlite3.connect(P.data('school-captures.sqlite', 'nju').as_uri() + '?mode=ro', uri=True) as con:
        for url, sha, blob in con.execute('select url,sha256,raw_zlib from live where status between 300 and 399 and raw_zlib is not null'):
            if url not in known:
                continue
            page = dict(url=url, sha256=sha, blob=blob)
            try:
                response = json.loads(sources.read_body(page))
            except (ValueError, AssertionError):
                continue
            location = response.get('location')
            if not isinstance(location, str):
                continue
            target = urljoin(url, location)
            for pi in known[url]:
                add(pi, target, url, sha, location, 'captured_redirect_location')
    label_pattern = re.compile(r'home\s?page|personal|个人|主页|publications|\bcv\b|website', re.I)
    excluded = re.compile(r'dblp\.|orcid\.|scholar\.|google\.|baidu\.|doi\.org|youtube\.|facebook\.|twitter\.|linkedin\.|researchgate\.|ieeexplore\.|acm\.org')
    for page in packet['pages']:
        if len(page['pi_candidates']) != 1:
            continue
        base = page.get('alternate_url') or page['url']
        for link in page['links']:
            if not link['url'] or not label_pattern.search(link['label'] or ''):
                continue
            url = urljoin(base, link['url']).split('#')[0]
            parsed = urlsplit(url)
            if excluded.search(parsed.hostname or '') or url == base:
                continue
            if parsed.hostname == urlsplit(base).hostname and parsed.path in ('', '/', '/index.htm', '/index.html', '/main.htm'):
                continue
            add(page['pi_candidates'][0], url, page['url'], page['sha256'], link['label'], 'literal_profile_href')
        text = Path(page['text_path']).read_text()
        assert hashlib.sha256(text.encode()).hexdigest() == page['text_sha256']
        for match in re.finditer(r'(?:个\s*人\s*主\s*页|个\s*人\s*网\s*页|personal\s+homepage)\s*[:：]?\s*(https?://[^\s<>"“”，。；]+)', text, re.I):
            url = match.group(1).rstrip('.,;:)]）}')
            add(page['pi_candidates'][0], url, page['url'], page['sha256'], match.group(0), 'literal_personal_homepage_text')
    result = dict(status='Fetch proposals only; no ownership, alias or identifier decisions', proposals=output)
    (ROOT / 'follow-source-proposals.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(proposals=len(output), kinds=dict(collections.Counter(r['kind'] for r in output)))))
    for item in output:
        print(json.dumps(item, ensure_ascii=False))


def capture():
    path = ROOT / 'follow-source-proposals.json'
    proposals = json.loads(path.read_text())['proposals']
    approved = json.loads((ROOT / 'approved-follow-sources.json').read_text())
    assert approved['proposal_sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert approved.get('reviewed_by') and approved.get('why')
    assert all(item in proposals for item in approved['targets'])
    con, seen, counts = W.con('nju'), set(), collections.Counter()
    for item in approved['targets']:
        url = item['url']
        if url in seen:
            continue
        seen.add(url)
        host = urlsplit(url).hostname
        if S.host_use('nju', host) != 'live':
            counts['charter_deferred'] += 1
            continue
        cached = con.execute('select status from live where url=?', (url,)).fetchone()
        if cached and cached[0] != -1:
            result = W.live(con, url)
        else:
            with W.shared_origin_slot(host, 2):
                result = W.live(con, url, min_delay=2)
        counts[str(result[0]) if result else 'policy_deferred'] += 1
        print(json.dumps(dict(pi=item['pi'], url=url, status=result[0] if result else None, counts=dict(counts)), ensure_ascii=False), flush=True)
    print(json.dumps(dict(complete=True, attempted=len(seen), counts=dict(counts))), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('propose', 'capture'))
    args = parser.parse_args()
    assert P.CODE.resolve() == (ROOT / 'private-nju').resolve()
    propose() if args.action == 'propose' else capture()
