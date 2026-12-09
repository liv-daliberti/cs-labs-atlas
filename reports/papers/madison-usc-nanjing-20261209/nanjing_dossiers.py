"""Join retained primary pages and DBLP originals into unaccepted person dossiers."""
import collections
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit, urlunsplit

spec = importlib.util.spec_from_file_location('_nanjing_dossier_sources', Path(__file__).with_name('nanjing_sources.py'))
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)
P, ROOT = sources.P, sources.ROOT
from pi_hierarchy import norm_title  # noqa: E402


def name_key(value):
    value = re.sub(r'\s+\d{4}$', '', value)
    return re.sub(r'[^a-z]+', ' ', value.casefold()).strip()


def url_key(value):
    value = urlsplit(value)
    return urlunsplit(('', value.netloc.lower(), value.path.rstrip('/'), value.query, ''))


def main():
    packet = json.loads((ROOT / 'profile-source-inventory.json').read_text())
    pis = json.loads((ROOT / 'baseline/nju/pis.json').read_text())
    persons = json.load(gzip.open(P.data('dblp-dump-persons-school.json.gz', 'nju'), 'rt'))['persons']
    homes = json.load(gzip.open(ROOT / 'dblp-owned-homepages.json.gz', 'rt'))['persons']
    for record in homes:
        assert hashlib.sha256(record['xml'].encode()).hexdigest() == record['sha256']
        if record['pid'] not in persons:
            persons[record['pid']] = dict(record, pubs=[])
    by_name, by_url = collections.defaultdict(set), collections.defaultdict(set)
    for pid, rec in persons.items():
        if rec.get('disambiguation'):
            continue
        for name in rec['names']:
            if len(name_key(name).split()) >= 2:
                by_name[name_key(name)].add(pid)
        for url in rec.get('urls') or []:
            by_url[url_key(url)].add(pid)
    pages = collections.defaultdict(list)
    for page in packet['pages']:
        if len(page['pi_candidates']) == 1:
            pages[page['pi_candidates'][0]].append(page)
    dossiers = []
    names_path = ROOT / 'source-name-candidates.json'
    source_names = collections.defaultdict(list)
    if names_path.exists():
        for row in json.loads(names_path.read_text())['candidates']:
            source_names[row['pi']].append(row)
    targets = collections.defaultdict(list)
    for target in packet['targets']:
        targets[target['pi']].append(target)
    title_owners = collections.defaultdict(set)
    for pid, rec in persons.items():
        for pub in rec.get('pubs') or []:
            title = norm_title(pub['title'])
            if len(title) >= 40:
                title_owners[title].add(pid)
    for pi in pis:
        candidates = collections.defaultdict(list)
        for name in pi['names']:
            if name.isascii() and len(name_key(name).split()) >= 2:
                for pid in by_name[name_key(name)]:
                    candidates[pid].append(dict(kind='existing_full_native_name', name=name))
        for row in source_names[pi['pi']]:
            for pid in by_name[name_key(row['name'])]:
                candidates[pid].append(dict(kind='literal_professional_name_candidate', **row))
        for target in targets[pi['pi']]:
            for pid in by_url[url_key(target['url'])]:
                candidates[pid].append(dict(kind='declared_profile_uri_candidate_protocol_insensitive',
                    url=target['url'], ownership_candidates=target['ownership_candidates']))
        for page in pages[pi['pi']]:
            text = Path(page['text_path']).read_text()
            assert hashlib.sha256(text.encode()).hexdigest() == page['text_sha256']
            normalized = norm_title(text)
            hits = collections.Counter(pid for title, owners in title_owners.items()
                if title in normalized for pid in owners)
            for pid, count in hits.items():
                if count >= 3:
                    candidates[pid].append(dict(kind='owned_page_title_overlap_candidate_only',
                        distinct_long_titles=count, source_url=page['url'], sha256=page['sha256']))
            header = re.split(r'[|–—]', page.get('title') or '', maxsplit=1)[0].strip()
            header = re.sub(r"(?i)(?:'s|’s)?\s+(?:home\s?page|personal\s+page)$", '', header).strip()
            if header.isascii() and 2 <= len(name_key(header).split()) <= 5:
                for pid in by_name[name_key(header)]:
                    candidates[pid].append(dict(kind='source_page_title_name_candidate', name=header,
                        source_url=page['url'], sha256=page['sha256']))
            for url in (page['url'], page.get('alternate_url')):
                if url:
                    for pid in by_url[url_key(url)]:
                        candidates[pid].append(dict(kind='exact_profile_url_in_original_person_record',
                            url=url, source_url=page['url'], sha256=page['sha256']))
            base = page.get('alternate_url') or page['url']
            for link in page['links']:
                literal = urljoin(base, link['url'])
                for pid in by_url[url_key(literal)]:
                    candidates[pid].append(dict(kind='profile_href_uri_candidate_protocol_insensitive',
                        url=literal, label=link['label'], source_url=page['url'], sha256=page['sha256']))
                matched = re.fullmatch(r'https?://(?:www\.)?dblp\.(?:org|uni-trier\.de)/pid/([\w/-]+?)(?:\.html)?/?', literal.split('#')[0])
                if matched:
                    pid = 'https://dblp.org/pid/' + matched.group(1).rstrip('/')
                    candidates[pid].append(dict(kind='literal_profile_dblp_href', url=literal, label=link['label'], source_url=page['url'], sha256=page['sha256']))
        selected = []
        for pid, reasons in candidates.items():
            record = persons.get(pid)
            if not record:
                selected.append(dict(pid=pid, reasons=reasons, missing_person_original=True))
                continue
            matches = []
            for page in pages[pi['pi']]:
                text = Path(page['text_path']).read_text()
                assert hashlib.sha256(text.encode()).hexdigest() == page['text_sha256']
                normalized = norm_title(text)
                titles = {p['key']:p['title'] for p in record.get('pubs') or []
                          if len(norm_title(p['title'])) >= 40 and norm_title(p['title']) in normalized}
                if titles:
                    matches.append(dict(url=page['url'], sha256=page['sha256'], distinct_long_titles=len(titles), titles=titles))
            selected.append(dict(pid=pid, names=record['names'], urls=record.get('urls') or [],
                affiliations=record.get('affiliations') or [], orcid=record.get('orcid') or [],
                pubs=len(record.get('pubs') or []), disambiguation=record.get('disambiguation'),
                reasons=reasons, title_matches=matches))
        dossiers.append(dict(pi=pi['pi'], names=pi['names'], baseline_papers=pi['counts']['labPapers'],
            current_dblp=pi['dblp'], current_openalex=pi['reviewedOpenAlex'], source_pages=pages[pi['pi']], candidates=selected))
    result = dict(status='Unaccepted source dossiers; no identity or census decision changed',
                  persons=len(persons), dossiers=dossiers)
    (ROOT / 'person-source-dossiers.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    empty = [d for d in dossiers if not d['baseline_papers']]
    print(json.dumps(dict(persons=len(persons), zero_labs=len(empty), zero_with_source_pages=sum(bool(d['source_pages'])for d in empty),
        zero_with_candidates=sum(bool(d['candidates'])for d in empty), zero_with_ten_title_candidates=sum(any(any(t['distinct_long_titles']>=10 for t in c.get('title_matches',[]))for c in d['candidates'])for d in empty))))


if __name__ == '__main__':
    assert P.CODE.resolve() == (ROOT / 'private-nju').resolve()
    main()
