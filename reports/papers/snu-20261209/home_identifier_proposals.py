"""Inspect retained owned pages for person identifiers and R-PAP-44 title proofs.

Produces proposals only. Never changes identity controls or native outputs.
"""
import collections
import gzip
import hashlib
import json
import re
import sqlite3
import subprocess
import zlib
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import atlas_paths as P
from pi_hierarchy import Name, norm_title
import school_config as S
from title_only_binding import decide
from owned_candidates import norm, flat


def main():
    root = P.SCRATCH / 'snu-papers-20261209'
    native = {p['pi']: p for p in json.loads((root / 'canonical-before/snu/pis.json').read_text())}
    persons_path = P.data('dblp-dump-persons-school.json.gz', 'snu')
    persons = json.load(gzip.open(persons_path, 'rt'))['persons']
    cache = json.load(gzip.open(root / 'dblp-snu-homepages.json.gz', 'rt'))['persons']
    for rec in cache:
        persons.setdefault(rec['pid'], dict(rec, pubs=[]))
    catalog_path = root / 'original-person-catalog.json.gz'
    if catalog_path.exists():
        for pid, rec in json.load(gzip.open(catalog_path, 'rt'))['persons'].items():
            persons[pid] = dict(rec, pubs=(persons.get(pid) or {}).get('pubs') or [])
    spellings = json.loads((root / 'self-spellings-review.json').read_text())
    targets = json.loads((root / 'homepage-targets.json').read_text())
    links = collections.defaultdict(set)
    for p in native.values():
        if p['lab'].get('url'):
            links[norm(p['lab']['url'])].add(p['pi'])
    follow_path = root / 'follow-url-approved.json'
    follow = {}
    if follow_path.exists():
        for row in json.loads(follow_path.read_text()):
            links[norm(row['url'])].update(links[norm(row['source_url'])] or {row['pi']})
            follow[norm(row['url'])] = row
    proofs_path = root / 'named-roster-homepage-proofs.json'
    proofs = {(r['pi'], norm(r['url'])): r for r in json.loads(proofs_path.read_text())} if proofs_path.exists() else {}
    # Host-partitioned workers append transactionally to this shared PRIVATE
    # capture database; their code-root aliases resolve into private-snu.
    stores = [P.data('school-captures.sqlite', 'snu')]
    pages = {}
    for store in stores:
        con = sqlite3.connect(store.as_uri() + '?mode=ro', uri=True)
        for url, sha, b, ct, at in con.execute('select url,sha256,raw_zlib,content_type,fetched_at from live where status=200 and raw_zlib is not null'):
            if norm(url) not in links:
                continue
            raw = zlib.decompress(b)
            assert hashlib.sha256(raw).hexdigest() == sha
            pages[url, sha] = dict(url=url, sha256=sha, raw=raw, content_type=ct, observed=at, store=str(store))
        con.close()
    out, unresolved = [], []
    for page in pages.values():
        owners = links[norm(page['url'])]
        if len(owners) != 1:
            unresolved.append(dict(url=page['url'], owners=sorted(owners), why='Shared native lab URL; requires person/source review'))
            continue
        name = next(iter(owners))
        p = native[name]
        aliases = [a for a in p.get('latinAliases') or [] if re.fullmatch(r"[A-Za-z][A-Za-z .,'\"-]*", a)]
        aliases = list(dict.fromkeys(aliases + (spellings.get(name) or {}).get('aliases', [])))
        is_pdf = page['raw'].startswith(b'%PDF')
        if is_pdf:
            parsed = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-', '-'], input=page['raw'], capture_output=True, timeout=60, check=True)
            text = flat(parsed.stdout.decode('utf-8', 'replace'))
            soup = None
            page['decoded_text_sha256'] = hashlib.sha256(parsed.stdout).hexdigest()
        else:
            soup = BeautifulSoup(page['raw'], 'html.parser')
            for node in soup(['script', 'style', 'noscript']):
                node.decompose()
            text = flat(soup.get_text(' ', strip=True))
        normalized = norm_title(text)
        named = [a for a in aliases if norm_title(a) and (norm_title(a) in normalized
                 or norm_title(' '.join(a.split()[-1:] + a.split()[:-1])) in normalized)]
        if not named:
            unresolved.append(dict(pi=name, url=page['url'], sha256=page['sha256'], why='Page needs explicit named-person/spelling review', excerpt=text[:800]))
            continue
        matcher = Name(aliases)
        candidates = {pid: rec for pid, rec in persons.items() if not rec.get('disambiguation')
                      and any(matcher.match(re.sub(r'\s+\d{4}$', '', n)) for n in rec['names'])}
        anchors = ([(urljoin(page['url'], a['href']), flat(a.get_text(' ', strip=True))) for a in soup.find_all('a', href=True)]
                   if soup else [(u.rstrip('.,;)'), 'literal printed PDF URL') for u in re.findall(r'https?://[^\s<>]+', text)])
        external = {norm(url): (url, label) for url, label in anchors if url.startswith(('https://', 'http://'))}
        for pid, rec in candidates.items():
            evidence = []
            for url in rec['urls']:
                if norm(url) == norm(page['url']):
                    evidence.append(dict(kind='same_owned_homepage', quote=page['url'], record_url=url))
                if norm(url) in external:
                    literal, label = external[norm(url)]
                    evidence.append(dict(kind='same_literal_external_identifier', quote=literal, label=label, record_url=url))
            for literal, label in anchors:
                hit = re.fullmatch(r'https?://(?:www\.)?dblp\.(?:org|uni-trier\.de)/pid/([\w/-]+?)(?:\.html)?/?', literal.split('#')[0])
                if hit and 'https://dblp.org/pid/' + hit.group(1).rstrip('/') == pid:
                    evidence.append(dict(kind='literal_owned_dblp_href', quote=literal, label=label))
            long_pubs = {norm_title(pub['title']): pub for pub in rec.get('pubs') or [] if len(norm_title(pub['title'])) >= 40}
            matches = [pub for title, pub in long_pubs.items() if title in normalized]
            title_review = None
            if len(matches) >= 10:
                population = {q: dict(names=d['names'], keys={r['key'] for r in d.get('pubs') or []}) for q, d in candidates.items()}
                # Carry the actual named directory href and each literal
                # same-site link; no claim that a directory linked a child URL.
                school_note = next((a for a in rec.get('affiliations') or [] if S.aff_rx('snu').search(a)), None)
                owner = proofs.get((name, norm(page['url'])))
                chain = [owner] if owner else []
                step = follow.get(norm(page['url']))
                if step and not owner:
                    owner = proofs.get((name, norm(step['source_url'])))
                    if owner:
                        chain = [owner, step]
                owned_page = dict(url=page['url'], sha256=page['sha256'], ownership_chain=chain) if chain else None
                accepted, why = decide([r['key'] for r in matches], population, pid, affiliated=bool(school_note),
                                       listing_linked_page=owned_page, pi_aliases=aliases)
                if accepted:
                    evidence.append(dict(kind='R-PAP-44', rule=why, distinct_exact_long_titles=len(matches),
                                         school_note=school_note, owned_page=owned_page))
                    title_review = matches
            if not evidence:
                continue
            out.append(dict(pi=name, pid=pid, record_names=rec['names'], orcid=rec.get('orcid') or [],
                            page={k: v for k, v in page.items() if k != 'raw'}, named_aliases=named,
                            evidence=evidence, title_review=title_review, source_text_excerpt=text[:1000]))
    result = dict(school='snu', source_persons=str(persons_path), source_persons_sha256=hashlib.sha256(persons_path.read_bytes()).hexdigest(),
                  proposals=out, unresolved=unresolved, canonical_writes=False)
    (root / 'homepage-identifier-proposals.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(pages=len(pages), proposals=len(out), people=len({r['pi'] for r in out}), unresolved=len(unresolved))))
    for row in out:
        print(json.dumps(dict(pi=row['pi'], pid=row['pid'], names=row['record_names'], url=row['page']['url'],
                              basis=[e['kind'] for e in row['evidence']], titles=len(row['title_review'] or [])), ensure_ascii=False))


if __name__ == '__main__':
    main()
