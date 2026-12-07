"""Bounded original-PDF recovery for every frozen CV50 lab, with literal author/affiliation bindings."""
import argparse
import collections
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import unicodedata
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

import atlas_paths as P
import cv50_recovery as R
import school_config as S
from dblp_recover import bare_key, page1_name_forms, page1_text, pdf_url, pdf_alternates
from labpage_audit import PaperIndex
from labpage_recover import page1_tie
from pihier.common import AFF, DBLP, norm_title, read
from pihier.names import Name
from pihier.papers import not_a_paper

DEST = R.OUT / 'pdfs'
SHORT_SCHOOL = {'mit': r'\bMIT\b', 'berkeley': r'\bUC Berkeley\b', 'ethz': r'\bETH Z(?:u|ü)rich\b'}
LABEL = re.compile(r'(?<![\w])([1-9]\d?)(?!\d)[ \t\n]+(?=[A-Z])')
SECTION = re.compile(r'^(?:Abstract|Introduction|Related|Background|Conclusion|Experiment|Method|Problem|Results?|Discussion|Preliminar|Implementation|Notation|Research |We |Our |This |In )', re.I)
ARTIFACT = re.compile(r'(?:^|[/_.?=&-])(?:posters?|slides?|presentation|supp(?:lement(?:ary)?)?|cv|resume)(?:[/_.?=&-]|$)', re.I)


def marker_tie(text, names, school):
    """An exact full-name marker must resolve to an explicit same-marker affiliation.

    No proximity credit when the printed PI has a different marker. Section
    numbers cannot lend their body text as affiliation blocks. School aliases
    apply only to this literal publication proof, never global identity.
    """
    text = unicodedata.normalize('NFKC', text)
    markers = set(); name_quotes = []
    for name in names:
        words = re.findall(r'[^\W\d_]+', name, re.UNICODE)
        if len(words) < 2 or len(words[0]) < 2 or len(words[-1]) < 2:
            continue
        pattern = r'(?<!\w)' + r'[ \t.\-]*'.join(re.escape(w) for w in words) + r'(?![A-Za-z])'
        for m in re.finditer(pattern, text[:2500], re.I):
            suffix = re.match(r'[ \t]*([1-9]\d?(?:[ \t]*,[ \t]*[1-9]\d?)*)(?!\d)', text[m.end():])
            if suffix:
                markers.update(re.findall(r'\d+', suffix[1]))
                name_quotes.append(' '.join(text[m.start():m.end() + suffix.end()].split()))
    if not markers:
        return None, [], False
    labels = list(LABEL.finditer(text))
    school_rx = re.compile('(?:' + AFF[school] + ')|(?:' + SHORT_SCHOOL.get(school, r'(?!)') + ')', re.I)
    excluded = S.field(S.get(school), 'affiliation.excluded_regex')
    for i, label in enumerate(labels):
        if label[1] not in markers:
            continue
        end = min(labels[i + 1].start() if i + 1 < len(labels) else len(text), label.end() + 420)
        block = text[label.end():end].strip()
        contacts = [(m.start(), m.end()) for m in re.finditer(r'\S+@\S+|https?://\S+', block)]
        school_matches = [m for m in school_rx.finditer(block) if not any(a <= m.start() < b for a, b in contacts)]
        if SECTION.match(block) or not school_matches:
            continue
        # A denied campus in this same affiliation block is held; another
        # separate explicit marker can still prove a genuine joint affiliation.
        if excluded and re.search(excluded, block, re.I):
            continue
        line_end = block.find('\n', school_matches[0].end())
        snippet = block[:line_end] if line_end >= 0 else block[:min(len(block), school_matches[0].end() + 60)]
        return 'marker', [name_quotes[0], label[1] + ' ' + ' '.join(snippet.split())], True
    return None, [], True


def people(school):
    result = {}
    for name, s in [('dblp-dump-persons.json.gz', None), ('dblp-dump-persons-school.json.gz', school)]:
        file = P.data(name, s)
        if file.exists():
            result.update(read(file).get('persons') or {})
    return result


def legacy_urls(school):
    file = P.data('dblp_pubs.json.gz', school)
    if not file.exists() and school in DBLP:
        file = P.archive_sweep(DBLP[school]) / 'raw/dblp_pubs.json.gz'
    if not file.exists():
        return {}
    return {bare_key(k): r.get('ee') or [] for k, r in read(file).get('pubs', {}).items()}


def pdf_locations(url):
    """Existing publisher URL patterns, with the correct PMLR volume layout first."""
    if not isinstance(url, str) or not url.startswith(('https://', 'http://')) or ARTIFACT.search(url):
        return []
    url = url.replace('http://', 'https://')
    if 'arxiv.org/abs/' in url:
        return [url.replace('/abs/', '/pdf/')]
    primary = pdf_url(url); alternatives = pdf_alternates(url)
    volume = re.search(r'proceedings.mlr.press/v(\d+)/', url)
    if volume and int(volume[1]) >= 200 and alternatives:
        return [alternatives[-1], *([primary] if primary else []), *alternatives[:-1]]
    if volume and int(volume[1]) < 100 and alternatives:
        return [alternatives[0], *([primary] if primary else [])]
    if 'Abstract-Datasets_and_Benchmarks.html' in url:
        return [url.replace('/hash/', '/file/').replace('-Abstract-Datasets_and_Benchmarks.html', '-Paper-Datasets_and_Benchmarks.pdf')]
    locations = list(dict.fromkeys([*([primary] if primary else []), *alternatives]))
    if not locations and urlsplit(url).hostname in {'doi.org', 'ojs.aaai.org', 'www.isca-speech.org', 'www.isca-archive.org'}:
        locations = [url]
    return locations


def run(rank, limit):
    import labpage_audit as la
    DEST.mkdir(parents=True, exist_ok=True)
    output = DEST / f'{rank:02}.json'
    previous = read(output) if output.exists() else {}
    if previous.get('complete'):
        return
    p = next(p for p in R.packets() if p['rank'] == rank)
    school, pi = p['school'], p['pi']
    review = next(r for r in read(R.BASE / 'first50/reviews.json') if r['rank'] == rank)
    persons = people(school); urls = legacy_urls(school)
    owned = {k: r for pid in p['pi_record'].get('dblp') or [] for r in (persons.get(pid) or {}).get('pubs') or [] for k in [r['key']]}
    selfnames = [re.sub(r'\s+\d{4}$', '', n) for pid in p['pi_record'].get('dblp') or [] for n in (persons.get(pid) or {}).get('names') or []]
    names = list(dict.fromkeys([*p['pi_record']['names'], *selfnames])); nm = Name(names)
    native = [r for line in gzip.open(P.data('lab_papers.jsonl.gz', school), 'rt') if (r := json.loads(line))['pi'] == pi]
    held = PaperIndex(native)
    already = set()
    for kind in ('dblp', 'labpage'):
        file = P.data(f'{kind}-recovered.jsonl.gz', school, root=R.OUT / 'inputs', layout='flat')
        if file.exists():
            already.update(r.get('dblp_key') or r.get('key') for line in gzip.open(file, 'rt') if (r := json.loads(line))['pi'] == pi)
    original = P.data

    def route(name, school=None, root=None, layout=None):
        if name in {'labpage-audit-captures.sqlite', 'labpage-captures.sqlite'}:
            target = original(name, school, root=R.OUT / 'pdf-capture-root', layout='flat')
            target.parent.mkdir(parents=True, exist_ok=True)
            return target
        return original(name, school, root=root, layout=layout)

    P.data = route
    os.environ['CS_ATLAS_LABPAGE_LIVE_ONLY'] = '1'
    kit = la.Kit(school)
    db = sqlite3.connect((R.OUT / 'recovery.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
    refs = [(key, json.loads(body)) for key, body in db.execute('select key,body from references_ where rank=? order by key', (rank,))]
    def priority(item):
        key, ref = item
        links = [*(ref.get('links') or []), *(urls.get(bare_key(key)) or [])]
        good = any(any(host in u for host in ('mlr.press', 'neurips.cc', 'thecvf.com', 'aclanthology.org', 'usenix.org', 'arxiv.org', 'isca-archive.org', 'ojs.aaai.org')) for u in links)
        open_doi = str(ref.get('doi') or '').startswith(('10.1609/', '10.21437/'))
        return (0 if good else 1 if open_doi else 2, key)
    refs.sort(key=priority)
    attempts = previous.get('attempts') or []; recoveries = previous.get('recoveries') or []
    counters = collections.Counter(previous.get('counters') or {})
    done = {r['key'] for r in attempts}
    def checkpoint(complete=False):
        value = dict(rank=rank, school=school, pi=pi, complete=complete, counters=dict(counters), recoveries=recoveries, attempts=attempts)
        temporary = output.with_suffix('.tmp')
        temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
        temporary.replace(output)
    for key, ref in refs:
        if counters['papers_attempted'] >= limit:
            break
        from_owned = any(s.get('source_kind') == 'owned_cv' for s in ref.get('sources') or [])
        if key in done or key in already or key.startswith('reference/') or (review['category'] == 'identity_review' and not from_owned):
            continue
        if not R.appointment(p['pi_record'], int(ref['year'])):
            continue
        if held.match(dict(ref, links=[*(ref.get('links') or []), *(['https://doi.org/' + ref['doi']] if ref.get('doi') else [])]))[0]:
            continue
        rec = owned.get(bare_key(key))
        if not rec and not from_owned:
            continue
        works = R.match_works(db, school, ref)
        byline = [re.sub(r'\s+\d{4}$', '', a[0]) for a in rec['authors']] if rec else [
            a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '' for a in (works[0].get('authorships') if works else []) or []]
        if not byline:
            continue
        row = dict(pi=pi, title=ref['title'], year=int(ref['year']), doi=ref.get('doi'), venue=ref.get('venue'),
                   byline=byline, arxiv=None, type=('conference-paper' if rec and rec['type'] == 'inproceedings' else (works[0].get('type') if works else 'article')))
        if not_a_paper(row):
            continue
        sources = list(ref.get('links') or []) + list(urls.get(bare_key(key)) or [])
        if ref.get('doi'):
            sources.append('https://doi.org/' + ref['doi'])
        for w in works:
            for location in [w.get('primary_location') or {}, *(w.get('locations') or [])]:
                sources.extend(u for u in (location.get('pdf_url'), location.get('landing_page_url')) if u)
        candidates = list(dict.fromkeys(u for source in sources for u in pdf_locations(source)))
        if not candidates:
            continue
        counters['papers_attempted'] += 1
        for url in candidates[:2]:
            # Only the public v1 copy can provide arXiv first-version evidence.
            ax = re.search(r'arxiv.org/(?:pdf|abs)/(\d{4}\.\d{4,5})', url)
            if ax:
                if row['year'] - (2000 + int(ax[1][:2])) >= 4:
                    continue
                url = f'https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/{ax[1][:4]}/{ax[1]}v1.pdf'
            response = kit.get(url, wb=False)
            content = response.get('content') or b''
            item = dict(key=key, title=ref['title'], url=url, status=response.get('status'), error=response.get('error'))
            if response.get('status') == 200 and not response.get('error') and not content.startswith(b'%PDF'):
                soup = BeautifulSoup(content, 'html.parser')
                pdf = soup.find('meta', attrs={'name': 'citation_pdf_url'})
                href = pdf.get('content') if pdf else next((a.get('href') for a in soup.find_all('a', href=True)
                    if '.pdf' in a['href'] or a.get('type') == 'application/pdf' or re.search(r'^(?:download )?pdf$', a.get_text(' ', strip=True), re.I)), None)
                if href:
                    actual = urljoin(response.get('final_url') or url, href)
                    response = kit.get(actual, wb=False)
                    content = response.get('content') or b''
                    item.update(landing=url, url=actual, status=response.get('status'), error=response.get('error'))
                    url = actual
            if response.get('status') != 200 or response.get('error') or not content.startswith(b'%PDF'):
                attempts.append(item); continue
            if len(content) > 24 << 20:
                item['reason'] = 'oversized_source_pdf'; attempts.append(item); continue
            sha = hashlib.sha256(content).hexdigest()
            file = DEST / (sha + '.pdf')
            if not file.exists():
                file.write_bytes(content)
            text = page1_text(content)
            title, head = norm_title(ref['title']), norm_title(text[:1400])
            if title not in head or head.index(title) > 400:
                item['reason'] = 'title_not_on_original_first_page'; attempts.append(item); continue
            byline_names = [n for n in byline if nm.match(n)]
            how, quotes, explicit_markers = marker_tie(text, [*names, *byline_names], school)
            if not how and not explicit_markers:
                how, quotes, _ = page1_tie(text, page1_name_forms([*names, *byline_names]), re.compile(AFF[school], re.I), [norm_title(ref['title'])])
                if how == 'title_not_on_page1':
                    how = None
            item.update(sha256=sha, how=how, quotes=quotes)
            attempts.append(item)
            if not how:
                continue
            kind = 'dblp' if rec else 'labpage'
            row['dblp_key' if rec else 'key'] = key
            row['evidence'] = dict(basis='page1_arxiv' if ax else 'page1_open', how=how, quotes=quotes,
                                   url=url, pdf_sha256=sha, source_file=str(file), dblp_key=key if rec else None,
                                   fetched_at=datetime.datetime.now(datetime.timezone.utc).isoformat(), cv50_rank=rank,
                                   **(dict(arxiv=ax[1]) if ax else {}))
            recoveries.append(dict(kind=kind, row=row)); counters['source_confirmed'] += 1
            break
        checkpoint()
    checkpoint(complete=True)
    print(json.dumps(dict(rank=rank, school=school, pi=pi, **counters), ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rank', type=int)
    parser.add_argument('--limit', type=int, default=20)
    args = parser.parse_args()
    if args.rank:
        run(args.rank, args.limit)
        return
    from concurrent.futures import ThreadPoolExecutor
    def one(rank):
        try:
            result = subprocess.run([str(P.PY), str(Path(__file__).resolve()), '--rank', str(rank), '--limit', str(args.limit)], timeout=1500, check=False)
            return dict(rank=rank, exit_code=result.returncode)
        except subprocess.TimeoutExpired:
            return dict(rank=rank, exit_code=0, status='bounded_navigation_time_limit', partial_evidence_retained=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, range(1, 51)))
    (R.OUT / 'pdf-runs.json').write_text(json.dumps(results, indent=2) + '\n')
    if any(r['exit_code'] for r in results):
        raise RuntimeError('Some PDF cases failed; successful evidence is retained for native admission')


if __name__ == '__main__':
    main()
