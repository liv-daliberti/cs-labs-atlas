"""Read original primary bytes and frozen complete DBLP records; do not bind IDs."""
import collections
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)
P = boot.P
from bs4 import BeautifulSoup
from pihier.common import norm_title
import dblp_dump_persons as D

scratch = P.SCRATCH / 'stage5-pku-five-primary-independent-20261206'
packet_path = P.SCRATCH / 'stage5-pku-20261206/five-more-primary-positive-proposals.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(packet_path) == 'eb3d04381d616b7aee37be84a63efa6cb8827fa04c724f5715e2f558bfd54c6f'
packet = json.loads(packet_path.read_text())
authority_path = Path(packet['cases'][0]['full_stock_original_authority']['path'])
assert sha(authority_path) == '17f9819245e70e77018c9baa7e8412db1e32b1a6d47c780dc45fb089cd30ef79'
authority = json.load(gzip.open(authority_path))
results = []
for case in packet['cases']:
    name, selected = case['literal_latin_name'], case['proposed_dblp']
    assert authority['persons'][selected] == case['complete_selected_bibliography']
    actual_candidates = {pid for pid, person in authority['persons'].items() if any(D.base(n) == D.base(name) for n in person['names'])}
    assert actual_candidates == {r['pid'] for r in case['all_complete_exact_name_candidate_inventory']}
    originals = {}
    soups = {}
    for kind in ['primary_official', 'primary_owned']:
        row = case[kind]
        path = Path(row['path'])
        assert sha(path) == row['sha256']
        soup = BeautifulSoup(path.read_bytes(), 'html.parser')
        soups[kind] = soup
        originals[kind] = {'url': row['url'], 'artifact': str(path), 'sha256': row['sha256']}
    own = soups['primary_owned']
    entries = []
    source_mode = 'Original HTML citation containers'
    if name == 'Meng Li':
        for node in own.select('div.pub-list-item.view-citation'):
            title = node.find('a', href=re.compile(r'^/publication/'))
            authors = node.select_one('.li-cite-author')
            if title and authors:
                assert 'Meng Li' in authors.get_text(' ', strip=True)
                entries.append({'title': title.get_text(' ', strip=True), 'authors': authors.get_text(' ', strip=True), 'quote': node.get_text(' ', strip=True)})
    elif name == 'Bonan Yan':
        script = next(s.get_text() for s in own.find_all('script') if 'const PUBS =' in s.get_text())
        position = script.index('const PUBS =') + len('const PUBS =')
        parsed, end = json.JSONDecoder().raw_decode(script[position:].lstrip())
        assert parsed == case['embedded_original_publications'] and len(parsed) == 61
        assert all('Bonan Yan' in e['authors'] for e in parsed)
        entries = [{'title': e['title'], 'authors': e['authors'], 'quote': json.dumps(e, ensure_ascii=False)} for e in parsed]
        source_mode = 'Author-provided literal JSON array in original HTML script, parsed as data only; no script execution/rendering claim'
    elif name == 'Hong Liu':
        for node in own.find_all('p'):
            text = node.get_text(' ', strip=True)
            if re.match(r'^\[\d+\]', text):
                assert '刘宏' in text
                entries.append({'citation': text, 'quote': text})
        assert len(entries) == 40
    elif name == 'Zhong Sun':
        for node in own.find_all('p', align='left'):
            text = node.get_text(' ', strip=True)
            if 'Sun' in text and len(text) > 40:
                entries.append({'citation': text, 'quote': text})
    href = case['primary_owned'].get('literal_dblp_selflink')
    actual_selflinks = [{'href': a['href'], 'label': a.get_text(' ', strip=True)} for a in own.find_all('a', href=True) if 'dblp' in a['href']]
    if href:
        assert href in {a['href'] for a in actual_selflinks}
        assert selected.rsplit('/pid/', 1)[1] in href
    source_matches = {}
    for pid in actual_candidates:
        records = authority['persons'][pid]['pubs']
        assert len(records) == len({r['key'] for r in records})
        matches = []
        for record in records:
            title = norm_title(record['title'])
            if len(title) < 35:
                continue
            found = [e for e in entries if (norm_title(e['title']) == title if 'title' in e else title in norm_title(e['citation']))]
            if found:
                matches.append({'key': record['key'], 'title': record['title'], 'year': record['year'],
                                'authors': [a[0] for a in record['authors']], 'primary_quote': found[0]['quote']})
        if matches:
            source_matches[pid] = {'distinct_keys': len({m['key'] for m in matches}), 'distinct_normalized_titles': len({norm_title(m['title']) for m in matches}), 'matches': matches}
    selected_person = authority['persons'][selected]
    results.append({'person': case['person'], 'literal_latin_name': name, 'selected_pid': selected,
                    'originals': originals, 'literal_selflinks': actual_selflinks, 'source_mode': source_mode,
                    'owned_citation_entries': len(entries), 'complete_selected_records': len(selected_person['pubs']),
                    'all_selected_keys_distinct': True, 'exact_name_candidates_in_frozen_authority': len(actual_candidates),
                    'source_owned_long_title_matches': source_matches,
                    'selected_person_metadata': {k: v for k, v in selected_person.items() if k not in ['pubs', 'orcid']}})
result = {'packet_sha256': sha(packet_path), 'authority_sha256': sha(authority_path), 'authority_people': len(authority['persons']),
          'raw_person_record_incidences': sum(len(p['pubs']) for p in authority['persons'].values()),
          'unique_publication_keys': len({r['key'] for p in authority['persons'].values() for r in p['pubs']}),
          'primary_only_source_inspection': results, 'scientific_source_written': False, 'verdicts': 'Separate genuine reviewer judgments; counts alone do not decide identity.'}
(scratch / 'primary-source-inspection.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
for r in results:
    print(r['literal_latin_name'], 'selectedrecords', r['complete_selected_records'], 'candidates', r['exact_name_candidates_in_frozen_authority'],
          'ownedsourceentries', r['owned_citation_entries'], 'selectedmatches', {k: v for k, v in r['source_owned_long_title_matches'].get(r['selected_pid'], {}).items() if k != 'matches'})
print('SOURCE_INSPECTION_SHA', sha(scratch / 'primary-source-inspection.json'))
