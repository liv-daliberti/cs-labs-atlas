"""Independently compare frozen DBLP authority to exact retained original bodies."""
import gzip
import hashlib
import html
import importlib.util
import json
import os
from pathlib import Path
import re

spec = importlib.util.spec_from_file_location('school_web', Path(os.environ['CS_ATLAS_TOOLS']) / 'school_web.py')
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)
P = boot.P
import dblp_dump_persons as D

q = P.SCRATCH / 'stage5-pku-20261206'
scratch = P.SCRATCH / 'stage5-pku-five-primary-independent-20261206'
source = q / 'next-owned-candidate-dblp-persons.json.gz'
original = q / 'next-owned-candidate-dblp-persons-original-xml.json.gz'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source) == '17f9819245e70e77018c9baa7e8412db1e32b1a6d47c780dc45fb089cd30ef79'
assert sha(original) == 'fee89b3ee63190c6a90c50fa0f7d054150545d273a88a66505bd2e2ece16dfc8'
cache = json.load(gzip.open(source))
bundle = json.load(gzip.open(original))
assert bundle['source_sha256'] == sha(source)
assert set(cache['persons']) == set(bundle['persons']) and len(bundle['persons']) == 152
works = {}
for pid, person in cache['persons'].items():
    original_person = bundle['persons'][pid]
    body = original_person['raw_person_xml']
    assert hashlib.sha256(body.encode()).hexdigest() == original_person['sha256']
    assert original_person['key'] == 'homepages/' + pid.split('/pid/', 1)[1]
    names = [D.text(a) for _, a in D.AUTH.findall(body)]
    urls = [D.text(u) for u in D.URL.findall(body)]
    notes = D.NOTE.findall(body)
    metadata = {'names': names, 'urls': urls,
                'orcid': sorted({m.group(1) for u in urls for m in [re.search(r'orcid\.org/([0-9X-]{19})', u)] if m}),
                'affiliations': [D.text(v) for t, v in notes if t == 'affiliation'],
                'disambiguation': any(t == 'disambiguation' for t, v in notes)}
    assert metadata == {k: v for k, v in person.items() if k != 'pubs'}, pid
    for record in person['pubs']:
        assert any(a[0] in names for a in record['authors'])
        if record['key'] in works:
            assert works[record['key']] == record
        works[record['key']] = record
assert set(works) == set(bundle['publications']) and len(works) == 4796
for key, record in works.items():
    source_record = bundle['publications'][key]
    body = source_record['raw_record_xml']
    assert hashlib.sha256(body.encode()).hexdigest() == source_record['sha256']
    author_names = [[D.text(a), (D.ORC.search(attr) or [None, None])[1]] for attr, a in D.AUTH.findall(body)]
    title, year = D.TITLE.search(body), D.YEAR.search(body)
    observed = {'key': key, 'title': D.text(title.group(1)) if title else '',
                'year': int(year.group(1)) if year else None,
                'dois': sorted({html.unescape(d).strip().lower() for d in D.DOI.findall(body)}), 'authors': author_names}
    assert observed == {k: v for k, v in record.items() if k != 'type'}, key
# Reconstruct each complete selected bibliography by exact original DBLP author strings.
packet = json.loads((q / 'five-more-primary-positive-proposals.json').read_text())
selected = []
for case in packet['cases']:
    pid = case['proposed_dblp']
    person = cache['persons'][pid]
    actual = {key for key, record in works.items() if any(a[0] in person['names'] for a in record['authors'])}
    assert actual == {r['key'] for r in person['pubs']}, pid
    selected.append({'person': case['person'], 'latin_name': case['literal_latin_name'], 'pid': pid,
                     'original_person_sha256': bundle['persons'][pid]['sha256'],
                     'complete_publication_keys': len(actual), 'complete_fields_exact': True})
result = {'reviewer': 'codex-ucsd-review-20261206', 'source_authority_sha256': sha(source), 'original_bundle_sha256': sha(original),
          'original_source_dump': bundle['dump'], 'all152_person_bodies_rehashed_and_metadata_parsed_equal': True,
          'all4796_publication_bodies_rehashed_and_title_year_DOIs_full_authors_parsed_equal': True,
          'raw_person_work_incidences': sum(len(p['pubs']) for p in cache['persons'].values()),
          'unique_work_keys': len(works), 'selected_case_source_checks': selected,
          'limit': 'Original bundle stores record inner XML. Outer record type is not independently re-derived here. Complete global dump coverage relies on retained stock two-pass extraction and successful original-body capture receipts; no new whole-dump reviewer scan or identity verdict inferred from counts.',
          'scientific_or_canonical_writes': False}
(scratch / 'original-xml-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('ORIGINAL_XML_CHECK_PASS', len(cache['persons']), len(works), 'selected', len(selected))
print('RESULT_SHA', sha(scratch / 'original-xml-verification.json'))
