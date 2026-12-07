"""Read-only independent source checks for three frozen PKU person proposals."""
import gzip
import hashlib
import html
import importlib.util
import json
import os
from pathlib import Path
import re
from urllib.parse import urljoin

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)
P = boot.P
from bs4 import BeautifulSoup
import dblp_dump_persons as D
from pihier.common import norm_title

q = P.SCRATCH / 'stage5-pku-20261206'
scratch = P.SCRATCH / 'stage5-pku-three-primary-independent-20261206'
packet_path = q / 'xie-qining-tang-primary-positive-proposals.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(packet_path) == '431860d94fcd591d583731bb651dfa1a21d58cf2cc9e436fc7a44a5c509f2dba'
packet = json.loads(packet_path.read_text())
authority_path = Path(packet['full_authority']['path'])
original_path = Path(packet['full_authority']['original_xml_path'])
assert sha(authority_path) == packet['full_authority']['sha256']
assert sha(original_path) == packet['full_authority']['original_xml_sha256']
cache = json.load(gzip.open(authority_path))
bundle = json.load(gzip.open(original_path))
assert bundle['source_sha256'] == sha(authority_path)
assert len(cache['persons']) == len(bundle['persons']) == 214
works = {}
for pid, person in cache['persons'].items():
    raw = bundle['persons'][pid]
    body = raw['raw_person_xml']
    assert hashlib.sha256(body.encode()).hexdigest() == raw['sha256']
    names = [D.text(a) for _, a in D.AUTH.findall(body)]
    urls = [D.text(u) for u in D.URL.findall(body)]
    notes = D.NOTE.findall(body)
    metadata = {'names': names, 'urls': urls,
                'orcid': sorted({m.group(1) for u in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})', u)] if m}),
                'affiliations': [D.text(v) for t, v in notes if t == 'affiliation'],
                'disambiguation': any(t == 'disambiguation' for t, v in notes)}
    assert metadata == {k: v for k, v in person.items() if k != 'pubs'}
    for record in person['pubs']:
        assert any(a[0] in names for a in record['authors'])
        if record['key'] in works:
            assert works[record['key']] == record
        works[record['key']] = record
assert set(works) == set(bundle['publications']) and len(works) == 5810
for key, record in works.items():
    raw = bundle['publications'][key]
    body = raw['raw_record_xml']
    assert hashlib.sha256(body.encode()).hexdigest() == raw['sha256']
    authors = [[D.text(a), (D.ORC.search(attr) or [None, None])[1]] for attr, a in D.AUTH.findall(body)]
    title, year = D.TITLE.search(body), D.YEAR.search(body)
    fields = {'key': key, 'title': D.text(title.group(1)) if title else '', 'year': int(year.group(1)) if year else None,
              'dois': sorted({html.unescape(d).strip().lower() for d in D.DOI.findall(body)}), 'authors': authors}
    assert fields == {k: v for k, v in record.items() if k != 'type'}, key

canonical_path = P.data('pis.json', 'pku')
canonical = {p['pi']: p for p in json.loads(canonical_path.read_text())}
cases = []
all_html = set()
for case in packet['cases']:
    pi, pid = case['person'], case['proposed_dblp']
    assert pi in canonical
    person = cache['persons'][pid]
    assert person == case['complete_selected_bibliography']
    candidates = {key for key, p in cache['persons'].items() if any(D.base(name) == D.base(case['literal_latin_name']) for name in p['names'])}
    assert candidates == {x['pid'] for x in case['complete_exact_name_candidate_inventory']}
    assert pid in candidates and not person['disambiguation']
    full_keys = {key for key, record in works.items() if any(a[0] in person['names'] for a in record['authors'])}
    assert full_keys == {r['key'] for r in person['pubs']}
    assert len(full_keys) == len(person['pubs'])
    sources = []
    soups = []
    for source in case['sources']:
        path = Path(source['path'])
        assert sha(path) == source['sha256']
        soup = BeautifulSoup(path.read_bytes(), 'html.parser')
        soups.append(soup)
        hrefs = [{'href': a['href'], 'resolved_url': urljoin(source['url'], a['href']), 'label': a.get_text(' ', strip=True)}
                 for a in soup.find_all('a', href=True)]
        sources.append({'url': source['url'], 'artifact': str(path), 'sha256': sha(path), 'actual_navigation': hrefs})
        all_html.add(str(path))
    # Two manually inspected distributed primary credits, not broad aggregate counts.
    examples = []
    for positive in case['positive_original_contexts'][1:3]:
        record = positive['work']
        assert works[record['key']] == record
        assert bundle['publications'][record['key']]['sha256'] == positive['original_record_sha256']
        title = norm_title(record['title'])
        nodes = [node for node in soups[-1].find_all(['p', 'li']) if title in norm_title(node.get_text(' ', strip=True))]
        nodes.sort(key=lambda node: len(node.get_text(' ', strip=True)))
        assert nodes
        quote = nodes[0].get_text(' ', strip=True)
        examples.append({'key': record['key'], 'title': record['title'], 'year': record['year'],
                         'DBLP_authors': [a[0] for a in record['authors']], 'original_record_sha256': positive['original_record_sha256'],
                         'primary_source_url': sources[-1]['url'], 'primary_source_sha256': sources[-1]['sha256'],
                         'actual_complete_citation_quote': quote})
    cases.append({'person': pi, 'literal_latin_name': case['literal_latin_name'], 'selected_pid': pid,
                  'complete_selected_records': len(full_keys), 'exact_name_candidates_in_retained_authority': sorted(candidates),
                  'original_person_xml': bundle['persons'][pid], 'original_primary_sources': sources,
                  'two_genuine_owned_title_examples': examples,
                  'canonical_existing_context': {k: canonical[pi].get(k) for k in ['pi', 'names', 'dblp', 'orcid', 'identityHold']}})
result = {'packet_sha256': sha(packet_path), 'authority_sha256': sha(authority_path), 'original_bundle_sha256': sha(original_path),
          'all214_person_bodies_hash_and_parsed_metadata_exact': True,
          'all5810_publication_bodies_hash_and_full_author_title_year_DOI_fields_exact': True,
          'raw_person_work_incidences': sum(len(p['pubs']) for p in cache['persons'].values()), 'unique_work_keys': len(works),
          'fresh_original_HTML_bodies_rehashed': len(all_html), 'canonical_PI_input_sha256': sha(canonical_path),
          'cases': cases, 'scope': 'Primary person/title identity only. No broad143/90 count, exact edition, secondary ID, period/calendar, paper admission or native audit approval.',
          'limits': 'Original bundle carries inner XML. Outer record types and full-dump completeness rely on retained stock export provenance; no new reviewer full-dump scan is claimed.',
          'scientific_or_canonical_writes': False}
(scratch / 'independent-source-inspection.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('ORIGINAL_SOURCE_CHECK_PASS', len(cache['persons']), len(works), 'HTML', len(all_html))
print('RESULT_SHA', sha(scratch / 'independent-source-inspection.json'))
