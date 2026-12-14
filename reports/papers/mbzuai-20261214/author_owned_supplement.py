"""Export every in-window citation in the one missing PI's retained profile."""
import hashlib
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
import atlas_paths as P

packet = P.SCRATCH / 'mbzuai-identity-independent-20261214/six-orcid-only-owned-citation-supplement-v2.json'
assert hashlib.sha256(packet.read_bytes()).hexdigest() == 'a2d970d03f57a4932a99b45dd49f2a36ee76af2c4e7f3a198d26978fb19bb3b4'
fact = next(r for r in json.loads(packet.read_text())['rows'] if r['pi'] == 'Alexandre Tsybakov')
source = fact['owned_source']
raw = Path(source['local_original']).read_bytes()
assert hashlib.sha256(raw).hexdigest() == source['sha256']
assert fact['literal_byline_and_citation_excerpt'] in raw.decode('utf8')
soup = BeautifulSoup(raw, 'html.parser')
citations = [e.get_text(' ', strip=True) for e in soup.find_all('li')
             if 'Tsybakov' in e.get_text() and re.search(r'\b(?:19|20)\d{2}\.', e.get_text())]
assert len(citations) == 5
window, excluded = [], []
for quote in citations:
    year = int(re.findall(r'\b(?:19|20)\d{2}\b', quote)[-1])
    if 2016 <= year <= 2026:
        window.append(quote)
    else:
        excluded.append(dict(quote=quote, year=year, reason='explicit citation year before the 2016 window'))
assert window == [fact['literal_byline_and_citation_excerpt']]
record = fact['individual_work_metadata']['record']
assert record['key'] == 'conf/nips/AkhavanPT20' and record['year'] == fact['year'] == 2020
assert 'Alexandre B. Tsybakov' in [a[0] for a in record['authors']]
result = dict(school='mbzuai', scope='bibliography_only_no_native_admission',
              authored_by='codex-mbzuai-1214', source_fact_sha256=hashlib.sha256(packet.read_bytes()).hexdigest(),
              source_fact_reviewer=json.loads(packet.read_text())['reviewed_by'],
              selected_profile_citations_checked=5, in_window_citations=1, excluded_outside_window=excluded,
              completeness_scope='All five citations in this retained owned profile were checked. Only one is in 2016–2026. This is not the author\'s complete lifetime bibliography.',
              citations=[dict(pi=fact['pi'], title=fact['title'], year=fact['year'], doi='',
                              paper_url=fact['direct_paper_url'], paper_url_provenance=fact['paper_url_provenance'],
                              individual_work_key=record['key'], evidence=dict(url=source['capture_url'],
                              original_url=source['url'], sha256=source['sha256'],
                              quote=fact['literal_byline_and_citation_excerpt'], quote_kind=fact['quote_kind']))])
target = Path(__file__).with_name('owned-bibliography-supplement.json')
target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(hashlib.sha256(target.read_bytes()).hexdigest(), 'one bibliography citation, zero new native admissions')
